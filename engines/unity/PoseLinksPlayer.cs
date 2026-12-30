using System;
using System.Collections.Generic;
using UnityEngine;

// Add to an actor with an AudioSource. Assign the dialogue clip, face and JSON asset.
[DisallowMultipleComponent]
public sealed class PoseLinksPlayer : MonoBehaviour
{
    [Serializable] public sealed class Frame { public float[] values; }
    [Serializable] public sealed class Take {
        public string schema;
        public int fps;
        public double duration;
        public string[] channels;
        public Frame[] frames;
    }
    [Serializable] public struct Alias { public string channel, blendShape; }
    public SkinnedMeshRenderer face;
    public AudioSource voice;
    public TextAsset performance;
    public Alias[] remap = new Alias[0];
    public bool playOnStart;
    public float offsetSeconds;
    public float maxWeight = 100f;
    private Take take;
    private Mesh mesh;
    private SkinnedMeshRenderer bound;
    private bool applied;
    private struct Binding { public int channel, index; public float rest; }
    private readonly List<Binding> links = new List<Binding>();

    void Start() {
        if (!voice) voice = GetComponent<AudioSource>();
        if (playOnStart) PlayDialogue();
        else LoadTrack();
    }
    public bool LoadTrack() {
        ResetFace();
        take = null;
        links.Clear();
        if (!face || !face.sharedMesh || !performance) return Fail("Assign face mesh and performance JSON");
        Take x;
        try { x = JsonUtility.FromJson<Take>(performance.text); }
        catch (Exception e) { return Fail(e.Message); }
        if (x==null || x.schema!="pose-links/1" || x.fps<1 || x.fps>240 ||
            !(x.duration>0 && x.duration<=86400) || x.frames==null || x.channels==null ||
            x.frames.Length!=(int)Math.Ceiling(x.duration*x.fps)+1 || x.channels.Length<1)
            return Fail("Unexpected performance format");
        foreach (var f in x.frames) {
            if (f==null || f.values==null || f.values.Length!=x.channels.Length) return Fail("Missing frame data");
            foreach (float v in f.values) if (!(v>=0 && v<=1)) return Fail("Invalid weight");
        }
        mesh=face.sharedMesh;
        bound=face;
        var used=new HashSet<int>();
        for (int c=0;c<x.channels.Length;c++) {
            var name=x.channels[c];
            if (remap!=null) foreach (var a in remap) if (a.channel==name) { name=a.blendShape; break; }
            if (string.IsNullOrEmpty(name)) continue;
            int index=mesh.GetBlendShapeIndex(name);
            if (index<0 || !used.Add(index)) continue;
            links.Add(new Binding { channel=c, index=index, rest=face.GetBlendShapeWeight(index) });
        }
        if (links.Count==0) return Fail("No matching blend shapes. Set Remap or change the output profile.");
        take=x;
        Debug.Log("Pose Links mapped "+links.Count+" of "+x.channels.Length+" channels",this);
        return true;
    }
    bool Fail(string msg) { Debug.LogWarning("Pose Links: "+msg,this); return false; }
    public void PlayDialogue() {
        if (!voice || !voice.clip) { Fail("Assign the matching audio clip"); return; }
        if (!LoadTrack()) return;
        if (Math.Abs(voice.clip.length-take.duration)>.1) { take=null; Fail("Audio length differs from track"); return; }
        voice.Play();
    }
    void LateUpdate() {
        if (take==null || !voice || !voice.clip) return;
        if (voice.isPlaying) {
            if (Math.Abs(voice.clip.length-take.duration)>.1) { ResetFace(); return; }
            EvaluateAtSeconds((double)voice.timeSamples/voice.clip.frequency);
        } else if (applied && voice.timeSamples==0) ResetFace();
    }
    public void EvaluateAtSeconds(double seconds) {
        if (take==null || !bound || bound.sharedMesh!=mesh || double.IsNaN(seconds+offsetSeconds)) return;
        int last=take.frames.Length-1;
        double f=Math.Min(last, Math.Max(0,(seconds+offsetSeconds)*take.fps));
        int a=(int)f, b=Math.Min(a+1,last);
        foreach (var link in links) {
            float x=take.frames[a].values[link.channel], y=take.frames[b].values[link.channel];
            bound.SetBlendShapeWeight(link.index,maxWeight*(x+(y-x)*(float)(f-a)));
        }
        applied=true;
    }
    public void ResetFace() {
        if (applied && bound && bound.sharedMesh==mesh)
            foreach (var link in links) bound.SetBlendShapeWeight(link.index,link.rest);
        applied=false;
    }
    void OnDisable() { ResetFace(); }
}
