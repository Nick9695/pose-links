---
name: pose-links
description: Animate a 3D character from a voice recording, create automatic lip sync and natural expressions, or pose a face, body and fingers. Use for spoken dialogue, timed mouth shapes, visemes, eye and brow acting, blinks and editable character animation in Blender, Unity or Unreal Engine. Includes local audio processing and engine adapters.
---

# Pose Links

Start from the user's audio, character and destination. Use paths relative to this file. No particular agent, cloud account or model API is required. With file and command access, do the work in a new take. Preserve the source scene, existing animation, audio and rig.

## Pick a starting point

- For body posing or individual fingers, go directly to the [body and hand guide](references/body.md). For gaze, blinks, brows or lips, use the [facial controls](references/face.md).
- For dialogue, use the compiler below and the requested engine adapter. The speech track is portable. The Blender rig controls are specific to Blender.
- For a demonstration, open [Pilot Speaking](examples/scenes/Pilot-Speaking.blend) or use the [sample take](examples/dialogue/performance.json) with its [voice recording](examples/dialogue/voice.wav). For a clean rig with body, fingers and face use [Pilot Face](examples/scenes/Pilot-Face.blend). Keep all examples unchanged.

## Dialogue from audio

1. Identify the speaker, language, face mesh and engine. Inspect the available blend shapes or rig controls. For multiple speakers use separate stems or user-confirmed isolated ranges per actor. Do not animate two characters from the same mixed dialogue by default. If only audio is available, generate the engine-neutral take now. A target mesh is needed to verify the final performance.
2. Use the local Python helper below. It recognizes speech sounds, creates timed mouth cues and derives blinks, gaze shifts, brow accents and cheek movement from pauses, emphasis and style. Choose a restrained style appropriate to the line. Add optional timed beats for a change of thought. Interpret the emotion from the dialogue and the user's direction. Avoid a smile on a serious line. Do not rely on audio volume alone for mouth shapes.
3. Choose `face` for Pilot and common jawOpen, mouthPucker and eyeBlinkLeft style rigs. Choose `visemes` for meshes with viseme_PP and viseme_aa shapes. Never drive two lip systems at once. If a custom rig has neither, inspect the control names and map only verified equivalents. A rigid head needs facial rigging first.
4. Apply to the requested engine. Verify lip closures, pauses, gaze, blink timing and existing animation. Return the new take, any edited scene or adapter and clear playback instructions. Report actual tests and unmatched channels. Avoid claiming in-engine playback based on a compile alone.

From this skill folder, using Python 3.9 or newer and a new output directory

```sh
python scripts/speech_sync.py "line.wav" "take-01" --style warm --acting 0.6
```

This produces `take-01/voice.wav` and `take-01/performance.json`. Use the exact pair. Seconds start at the beginning of the recording including leading silence. For optional transcripts, language selection, expression beats, dependencies, and reusable test commands see [the speech guide](references/speech.md).

## Engine routes

- **Blender**. See [Blender setup](references/blender.md). Bake the take to an editable copy using `scripts/bake_blender.py` or the Dialogue panel. For non-speech work use [face controls](references/face.md) and [body and hand controls](references/body.md).
- **Unity**. See [Unity playback](references/unity.md). Add `engines/unity/PoseLinksPlayer.cs` to the project and apply the take to a SkinnedMeshRenderer using the matching AudioSource. Preserve Animator and rig constraints.
- **Unreal Engine**. See [Unreal playback](references/unreal.md). The source plugin in `engines/unreal/PoseLinks` provides a Blueprint-callable C++ component for skeletal mesh morph targets. Use the matching Sound Wave or explicitly evaluate at audio time.
- **Other tools**. See [track format](references/format.md). Sample the normalized channel array at audio time. Adapt to the target's units, axes and neutral values. A native adapter is necessary for an engine that cannot read the data directly.

For a posing-only request skip speech analysis. Use the target's existing IK, finger and facial controllers. The included automatic humanoid rig builder runs in Blender. The game-engine components handle facial animation on already rigged characters.

## Review

Sample at least one bilabial closure if present, an open vowel, a rounded vowel, a pause and the end. Match a fast M, B or P at the center of the cue, with minimal jaw opening. Check F and V for lower-lip contact. Check at full speed with sound, then muted. Reduce expression strength for excessive motion. If acting already exists, use `--acting 0` to preserve non-speech channels. Keep any correction aligned to the original audio time. If words or mood are ambiguous, distinguish an automatic first pass from reviewed acting.

For distribution or agent discovery see [installation](references/install.md).
