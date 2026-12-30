"""Run with blender -b input.blend --disable-autoexec --python-exit-code 1 -P bake_blender.py -- ..."""
import argparse
import bpy
import sys
import json
from pathlib import Path
import runpy

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('take',type=Path,help='Directory with performance.json and voice.wav')
parser.add_argument('output',type=Path,help='New .blend file')
parser.add_argument('--face',default='PL Face',help='Exact Blender object name')
parser.add_argument('--start',type=int,default=1)
parser.add_argument('--trim',action='store_true',help='Set the scene playback range to the take')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
dest=args.output.absolute()
if dest.exists() or dest.suffix.lower()!='.blend':
    raise ValueError('Choose an unused .blend destination')
face=bpy.context.scene.objects.get(args.face)
if face is None:
    raise ValueError('Face object missing: '+args.face)
take=args.take.absolute()
track=json.loads((take/'performance.json').read_text(encoding='utf-8-sig'))
pl=runpy.run_path(str(Path(__file__).absolute().parents[1]/'engines'/'blender'/'pose_links.py'))
first,last,count=pl['bake_speech'](face,track,take/'voice.wav',args.start)
if args.trim:
    bpy.context.scene.frame_start=first
    bpy.context.scene.frame_end=last
dest.parent.mkdir(parents=True,exist_ok=True)
if 'FINISHED' not in bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True):
    raise RuntimeError('Save failed')
print('Baked',count,'channels at frames',first,'to',last)
