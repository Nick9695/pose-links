# Pose Links take format

Keep performance.json with voice.wav. The schema string is pose-links/1. Duration is WAV seconds, fps is the integer sample rate of the control track and channels is an ordered array of names. Each frames entry holds a values array in the same order. The number of rows is ceil(duration × fps) + 1. Every weight is in [0,1]. The last sample holds the endpoint. Use fractional audio time, clamp to the sample range and linearly interpolate adjacent rows. Preserve the original value of every unmapped channel. A positive offset samples later motion at the same sound time.

The JSON also includes profile, style, acting, recognizer, optional beats, blink times and mouthCues. The latter are time spans in seconds, not transcripts. Mouth cues use X for rest, A for bilabial closure, B for a narrow consonant, C and D for increasingly open vowels, E and F for rounded forms, G for F/V and H for the L-like shape. These coarse shapes intentionally combine multiple speech sounds.

The face profile uses a subset of common ARKit-style channel names with additional nonnegative left and right targets. The visemes profile maps X A B C D E F G H to viseme_sil, viseme_PP, viseme_SS, viseme_E, viseme_aa, viseme_O, viseme_U, viseme_FF and viseme_nn respectively. These are approximations. Expressions require corresponding eye, brow, cheek and smile targets. Map the exact mesh names. Blender Pilot combines normalized channels into its signed custom properties. Unity multiplies by a configurable maximum, typically 100. Unreal passes normalized values.

Engine-neutral interpolation example

```python
def sample(take, seconds):
    rows = take["frames"]
    x = max(0, min(len(rows)-1, seconds*take["fps"]))
    a = int(x)
    b = min(a+1, len(rows)-1)
    return {name: p+(q-p)*(x-a) for name,p,q in
            zip(take["channels"], rows[a]["values"], rows[b]["values"])}
```
