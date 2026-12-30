"""Offline Pose Links dialogue compiler. Python 3.9+ standard library."""
import argparse
from array import array
import bisect
import json
import math
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import wave

# jaw, pucker, stretch, seal, lower roll, funnel. A is the closed M/B/P shape.
SHAPES = {
    'X':(0,0,0,0,0,0), 'A':(0,0,0,1,.26,0),
    'B':(.19,0,.49,0,.06,0), 'C':(.46,.02,.56,0,0,0),
    'D':(.86,.06,.14,0,0,.09), 'E':(.55,.48,0,0,0,.42),
    'F':(.28,.92,0,0,0,.25), 'G':(.15,.04,.16,0,.86,0),
    'H':(.38,.04,.26,0,.05,.04)
}
OVR = dict(zip("XABCDEFGH",("sil","PP","SS","E","aa","O","U","FF","nn")))
STYLES = {
    # smile, inner brow, outer brow, squint, cheek
    'neutral':(.06,.03,.02,.02,.03),
    'warm':(.41,.1,.14,.12,.23),
    'curious':(.11,.35,.39,.07,.07),
    'serious':(-.11,-.29,.06,.24,.05),
    'concerned':(-.28,.51,.02,.11,.08),
    'bright':(.68,.21,.29,.26,.45)
}
def clamp(x):
    return min(1.,max(0.,x))

def smooth(x):
    t=clamp(x)
    return t*t*(3-2*t)

def exe_path(explicit=None):
    if explicit or os.environ.get('RHUBARB_PATH'):
        p=Path(explicit or os.environ['RHUBARB_PATH']).expanduser().absolute()
        if not p.is_file():
            raise ValueError("Check the path to the Rhubarb executable")
        return str(p)
    name='rhubarb.exe' if os.name=='nt' else 'rhubarb'
    root=Path(__file__).resolve().parent
    for p in (root/'tools'/name,root.parent/'tools'/name):
        if p.is_file():
            return str(p)
    if shutil.which(name):
        return shutil.which(name)
    raise RuntimeError("Provide --rhubarb /path/to/rhubarb or --cues timed.json")

def run(cmd,timeout):
    res=subprocess.run(cmd,capture_output=True,timeout=timeout,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if res.returncode:
        raise RuntimeError(res.stderr.decode('utf-8','replace')[-1100:] or 'Audio processing failed')

def decode(src,dest):
    # Preserve full-quality PCM speech for playback. Compute a separate mono envelope.
    try:
        with wave.open(str(src),'rb') as f:
            direct=f.getsampwidth()==2 and f.getnchannels() in (1,2) and f.getcomptype()=='NONE'
    except (wave.Error,EOFError):
        direct=False
    if direct:
        shutil.copyfile(src,dest)
    else:
        ff=shutil.which('ffmpeg')
        if not ff:
            raise RuntimeError("This format needs FFmpeg on PATH, or provide 16-bit mono/stereo PCM WAV")
        run([ff,'-nostdin','-v','error','-protocol_whitelist','file,pipe','-i',str(src),
             '-map','0:a:0','-vn','-ar','48000','-ac','2','-c:a','pcm_s16le',str(dest)],600)
    env=[]
    with wave.open(str(dest),'rb') as f:
        rate=f.getframerate()
        length=f.getnframes()/rate
        if not .05<=length<=3600:
            raise ValueError("Provide a dialogue clip between 50 ms and one hour")
        block=max(1,round(rate/100))
        while True:
            data=array('h',f.readframes(block))
            if not data:
                break
            if sys.byteorder!='little':
                data.byteswap()
            env.append(math.sqrt(sum(n*n for n in data)/len(data)))
    if len(env)<math.floor(length*rate/block):
        raise ValueError("Truncated WAV")
    scale=max(50,sorted(env)[int(len(env)*.94)])
    return length,[clamp(e/scale) for e in env],rate/block

def read_cues(raw,length):
    reported=raw.get('metadata',{}).get('duration',length)
    if not math.isfinite(reported) or abs(reported-length)>.08:
        raise ValueError("Mouth cues and recording differ in duration")
    cues=[]
    prev=0.
    for cue in raw['mouthCues']:
        a,b,v=float(cue['start']),float(cue['end']),cue['value']
        if v not in SHAPES or not (prev-1e-6<=a<b<=length+.025) or a<0:
            raise ValueError("Invalid, overlapping or out-of-range speech cue")
        if a>prev+1e-6:
            cues.append((prev,a,'X'))
        if a<length:
            cues.append((a,min(b,length),v))
        prev=b
    if not cues:
        raise ValueError("No speech cues returned")
    if prev<length:
        cues.append((prev,length,'X'))
    return cues

def compile_take(length,env,hz,cues,fps,style,acting,beats,profile,seed):
    if not 12<=fps<=120 or not 0<=acting<=1 or style not in STYLES or profile not in ('face','visemes'):
        raise ValueError("Invalid sample rate, acting strength, style or mapping")
    rng=random.Random(seed)
    ends=[c[1] for c in cues]
    changes=[(0.,style,1.)]
    for beat in beats:
        t,name,weight=float(beat['time']),beat['style'],float(beat.get('weight',1))
        if not changes[-1][0]<=t<length or name not in STYLES or not 0<=weight<=1:
            raise ValueError("Expression beats need ordered seconds, a valid style and weight 0..1")
        changes.append((t,name,weight))
    def energy(t):
        j=min(len(env)-1,max(0,int(t*hz)))
        sl=env[max(0,j-3):j+4]
        return sum(sl)/len(sl)
    # Anchor blinks to pauses when possible. Alternate small eye shifts with focus holds.
    pauses=[(a,b) for a,b,v in cues if v=='X' and b-a>=.19 and a>.1 and b<length-.05]
    blinks=[]
    for a,b in pauses:
        t=a+min(.19,(b-a)*.53)
        if t-(blinks[-1] if blinks else -.45)>1.85:
            blinks.append(t)
    for right in list(blinks)+[length]:
        before=max([t for t in blinks if t<right] or [0])
        while right-before>4.65:
            j=before+rng.uniform(2.6,3.8)
            before=min((j+k*.025 for k in range(-9,10)),key=energy)
            blinks.append(before)
    blinks.sort()
    shifts=[(0.,0.,0.)]
    t=.68
    while t<length-.35:
        shifts.append((t,rng.uniform(-.31,.31),rng.uniform(-.18,.19)))
        t+=rng.uniform(1.0,2.4)
    stresses=[]
    for j in range(5,len(env)-4,3):
        if env[j]>.60 and env[j]>=max(env[j-3],env[j+3]) and (not stresses or j/hz-stresses[-1]>.62):
            stresses.append(j/hz)
    frames=[]
    ci=si=bi=ai=0
    for i in range(math.ceil(length*fps)+1):
        t=min(i/fps,length)
        j=min(len(cues)-1,bisect.bisect_right(ends,t))
        a,b,v=cues[j]
        mix={v:1.}
        # Smooth neighboring shapes with a short lead into the next consonant.
        for z in (j-1,j):
            if z<0 or z+1>=len(cues):continue
            u,end,prev=cues[z]
            start,nxt,nv=cues[z+1]
            w=min(.044,.44*(end-u),.44*(nxt-start))
            if w<=0 or prev==nv:continue
            if end-w<=t<=end+w:
                f=smooth((t-end+w)/(2*w))
                mix={prev:1-f,nv:f}
                break
        jaw,pucker,stretch,seal,roll,funnel=[sum(SHAPES[k][q]*f for k,f in mix.items()) for q in range(6)]
        if v=='A' and t-a>=.008 and b-t>=.008:
            jaw=0.; seal=1.
        e=energy(t)
        jaw*=.75+.29*e
        if v=='X' and b-a>.1 and a+.044<=t<=b-.044:
            jaw=0.
        row={}
        if profile=='face':
            row.update(jawOpen=jaw,mouthClose=seal,mouthPucker=pucker,mouthFunnel=funnel,
                       mouthRollLower=roll,mouthStretchLeft=stretch,mouthStretchRight=stretch,
                       mouthUpperUpLeft=.28*roll,mouthUpperUpRight=.28*roll,
                       mouthLowerDownLeft=.21*jaw,mouthLowerDownRight=.21*jaw)
        else:
            for k,shape in OVR.items():
                row['viseme_'+shape]=mix.get(k,0.)
        if acting:
            while ci+1<len(changes) and changes[ci+1][0]<=t:ci+=1
            while si+1<len(shifts) and shifts[si+1][0]<=t:si+=1
            while bi<len(blinks) and blinks[bi]<t-.28:bi+=1
            while ai<len(stresses) and stresses[ai]<t-.45:ai+=1
            def values(n):
                return [v*changes[n][2] for v in STYLES[changes[n][1]]]
            f=smooth((t-changes[ci][0])/.32)
            smile,inner,outer,squint,cheek=[(1-f)*x+f*y for x,y in zip(values(max(0,ci-1)),values(ci))]
            peak=sum(math.exp(-((t-s+.05)/.145)**2) for s in stresses[ai:ai+2])
            def gaze(q):
                old=shifts[max(0,si-1)][q]
                return (old+(shifts[si][q]-old)*smooth((t-shifts[si][0])/.102))*acting
            x,y=gaze(1),gaze(2)
            row['browInnerUp']=acting*(max(0,inner)+.19*peak+.045*e)
            for s,sign in [('Left',1),('Right',-1)]:
                dt=t-blinks[bi]-.009*sign if bi<len(blinks) else 1.
                row['eyeBlink'+s]=smooth((dt+.069)/.067)*(1-smooth((dt-.023)/.119))
                row['eyeLookOut'+s]=max(0,sign*x)
                row['eyeLookIn'+s]=max(0,-sign*x)
                row['eyeLookUp'+s]=max(0,y)
                row['eyeLookDown'+s]=max(0,-y)
                bias=1+sign*(.09+.035*math.sin(3*t))
                row['browOuterUp'+s]=acting*(outer+.23*peak)*bias
                row['browDown'+s]=acting*max(0,-inner)*bias
                row['cheekSquint'+s]=acting*cheek*(.84+.16*e)*bias
                row['eyeSquint'+s]=acting*(squint+.04*e)*bias
                row['mouthSmile'+s]=acting*max(0,smile)*bias*(1-.66*pucker-.3*seal)
                row['mouthFrown'+s]=acting*max(0,-smile)*bias
        if not frames: channels=list(row)
        frames.append({'values':[round(clamp(row[k]),5) for k in channels]})
    return dict(schema='pose-links/1',fps=fps,duration=length,channels=channels,frames=frames,
                profile=profile,style=style,acting=acting,blinks=blinks,beats=beats,
                mouthCues=[dict(start=a,end=b,value=v) for a,b,v in cues])

def generate(audio,out,*,rhubarb=None,cues=None,transcript=None,language='en',fps=60,
             style='warm',acting=.65,beats=None,profile='face',seed=42):
    src=Path(audio).expanduser().absolute()
    dest=Path(out).expanduser().resolve()
    if not src.is_file(): raise ValueError("Choose a local dialogue file")
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():raise FileExistsError("Choose a new take folder: "+str(dest))
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        tmp=Path(tmp)
        stage=tmp/'stage'
        stage.mkdir()
        wav=stage/'voice.wav'
        duration,env,hz=decode(src,wav)
        if cues:
            raw=json.loads(Path(cues).read_text(encoding='utf-8-sig'))
        else:
            engine=exe_path(rhubarb)
            result=tmp/'cues.json'
            cmd=[engine,'-q','-r','pocketSphinx' if language=='en' else 'phonetic',
                 '-f','json','--extendedShapes','GHX','-o',str(result)]
            if transcript and language=='en':
                cmd+=['-d',str(Path(transcript).absolute())]
            run(cmd+[str(wav)],max(120,round(10*duration)))
            raw=json.loads(result.read_text(encoding='utf-8-sig'))
        track=compile_take(duration,env,hz,read_cues(raw,duration),fps,style,acting,beats or [],profile,seed)
        track['recognizer']='provided' if cues else ('pocketSphinx' if language=='en' else 'phonetic')
        if not any(k['value']!='X' for k in track['mouthCues']):
            raise ValueError("No speech found. Check the recording or supply aligned mouth cues.")
        (stage/'performance.json').write_text(json.dumps(track,separators=(',',':'),allow_nan=False),encoding='utf-8')
        stage.rename(dest)
    return track

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('audio')
    p.add_argument('out',help='New take directory')
    for key in ('rhubarb','cues','transcript','beats'):p.add_argument('--'+key)
    p.add_argument('--language',default='en',help='en for English, other values select phonetic recognition')
    p.add_argument('--fps',type=int,default=60)
    p.add_argument('--seed',type=int,default=42)
    p.add_argument('--acting',type=float,default=.65,help='0 for speech only, 0..1 for expression strength')
    p.add_argument('--style',choices=STYLES,default='warm')
    p.add_argument('--profile',choices=('face','visemes'),default='face')
    args=vars(p.parse_args())
    try:
        if args['beats']: args['beats']=json.loads(Path(args['beats']).read_text(encoding='utf-8-sig'))
        take=generate(**args)
        print(f"{take['duration']:.3f}s | {len(take['mouthCues'])} mouth cues | {len(take['channels'])} channels | {args['out']}")
    except (ValueError,RuntimeError,OSError,KeyError,subprocess.TimeoutExpired) as exc:
        p.error(str(exc))
if __name__=='__main__':cli()
