# Pose Links

**Turn recorded dialogue into editable facial animation.** Pose a character in Blender, adjust individual fingers and eyelids, then play the same speech track on a rigged character in Unity or Unreal Engine.

![Pilot showing full-body IK handles, articulated fingers and changing facial expressions](media/preview.gif)

**[Download the Windows bundle](https://github.com/Nick9695/pose-links/releases/download/v4.0.0/Pose-Links-4.0.0.zip)** · **[Try the speaking character](https://github.com/Nick9695/pose-links/releases/download/v4.0.0/Pilot-Speaking.blend)** · **[All downloads](https://github.com/Nick9695/pose-links/releases/tag/v4.0.0)**

## Meet Pilot

Open [Pilot-Speaking.blend](https://github.com/Nick9695/pose-links/releases/download/v4.0.0/Pilot-Speaking.blend) in Blender 5.2 and press **Space**. The scene includes the voice and keyframes. You can play it without installing an add-on.

[![Pilot asks a question, blinks and smiles as the playhead moves across the speech waveform. Select to open the video with sound.](media/dialogue.gif)](media/Pilot-speech.mp4)

[Watch with sound](media/Pilot-speech.mp4) · [Inspect the original WAV](examples/dialogue/voice.wav) · [Explore the animation data](examples/dialogue/performance.json)

Scrub to **frame 27** to see the lips seal on the *P* in “Pilot.” At **frame 45**, Pilot blinks during a pause. At **frame 65**, the lips round for “you.” The last line changes from warm to bright as the smile appears.

## What you can control

| Open the scene | Try it in Blender |
| --- | --- |
| [Body and foot placement](examples/scenes/Pilot.blend) | Grab a wrist or ankle with **G**. Aim elbows and knees with the diamonds. Lower the hips while keeping the feet planted within reach. Adjust how much a hand pulls the body along. |
| [Ten independent fingers](examples/scenes/Pilot-Hands.blend) | Use **50 hand controls** for curl, spread, thumb opposition and individual bends across **30 joints**. Start from a fist, point or peace sign, then key just one hand. |
| [Facial controls](examples/scenes/Pilot-Face.blend) | Select the visor and open **Object Properties → Custom Properties**. Try `Inner Brow.L` at 0.15 and `Smile.R` at 0.25. Pilot has **44 controls** for gaze, eyelids, brows, cheeks and lips. |
| [Facial acting](examples/scenes/Pilot-Acting.blend) | Compare a blink at frame 60, surprise at 77 and a wink at 145. In the add-on, change the strength of nine expression presets or adjust how fast each eyelid closes, holds and reopens. |
| [Automatic lip sync](examples/scenes/Pilot-Speaking.blend) | Edit the baked animation or generate a new take. Keep existing acting by generating mouth motion alone. |

[Watch the fingers move](media/Finger-poses.mp4) · [Watch the facial performance](media/Pilot-expressions.mp4) · [Body and hand guide](references/body.md) · [Face guide](references/face.md)

## Choose your workflow

| I want to… | Start here |
| --- | --- |
| Install the Blender panel on Windows | [Windows add-on with offline speech recognition](https://github.com/Nick9695/pose-links/releases/download/v4.0.0/Pose-Links-Blender-Windows.zip) |
| Use Blender with my own Rhubarb executable | [Portable Blender add-on](https://github.com/Nick9695/pose-links/releases/download/v4.0.0/Pose-Links-Blender.zip) |
| Use an agent or run the Python tools | [Windows bundle with examples](https://github.com/Nick9695/pose-links/releases/download/v4.0.0/Pose-Links-4.0.0.zip) or [portable source](https://github.com/Nick9695/pose-links/archive/refs/tags/v4.0.0.zip) |
| Play dialogue in a game | [Unity C# player](engines/unity/PoseLinksPlayer.cs) or [Unreal Engine plugin](engines/unreal/PoseLinks) |

### Blender

1. Download one of the Blender add-on ZIPs above. In **Preferences → Add-ons → Install from Disk**, select the ZIP and enable Pose Links.
2. Open [Pilot-Face.blend](examples/scenes/Pilot-Face.blend) for a clean take. Select the dark visor in Object Mode and move to the first speech frame.
3. Press **N** in the 3D viewport. Choose **Pose Links → Dialogue → Sync Audio or Take JSON**. Select a recording, choose an expression style, then play the result.

The add-on packs the sound into the scene and creates editable keys. When using your own character, check its facial shape names first. For body posing, start with a simple humanoid armature or reuse the controls on an existing production rig. [Blender setup and limitations](references/blender.md)

### Codex, Claude Code, Antigravity and other agents

Pose Links has one [SKILL.md](SKILL.md) and works through local files and commands. Place the extracted folder in the project directory for your agent.

| Agent | Project location |
| --- | --- |
| Codex or Google Antigravity | `.agents/skills/pose-links/` |
| Claude Code | `.claude/skills/pose-links/` |
| Other agents with file and command access | Open [SKILL.md](SKILL.md) and follow its relative paths. |

Give the agent a character and recording, then try this prompt.

> Use Pose Links to animate Pilot from my recording. Keep the eyes on the listener. Raise one eyebrow during the question and let a small smile appear on the last line. Save an editable Blender copy with the audio.

[Agent setup](references/install.md) · [Example transcript](examples/dialogue/line.txt) · [Timed expression changes](examples/dialogue/beats.json)

### Unity and Unreal Engine

The same **`voice.wav` + `performance.json`** pair drives both players. They sample facial weights at audio playback time. Use the character's existing facial shapes and remap names where needed. The body rig builder runs in Blender.

| Engine | Integration | Tested scope |
| --- | --- | --- |
| [Blender](references/blender.md) | IK, fingers, expressions, dialogue baking and packed sound | All five example scenes passed in Blender 5.2.1. |
| [Unity](references/unity.md) | C# component for `SkinnedMeshRenderer` and `AudioSource` | 412 playback and interpolation checks in a C# harness. Unity Editor playback remains unverified. |
| [Unreal Engine](references/unreal.md) | Blueprint-callable C++ component for skeletal mesh morph targets | Compiled and linked against Unreal Engine 5.9. Character playback remains unverified. |

Use [the track format](references/format.md) to build an adapter for another engine.

## Reproduce the sample locally

With Python 3.9 or newer, run this from the repository root. It uses the included mouth timings and works offline without a recognizer.

```sh
python scripts/speech_sync.py examples/dialogue/voice.wav take-demo --cues examples/dialogue/performance.json --beats examples/dialogue/beats.json --acting 0.83
```

With Blender on your PATH, bake those controls into a new scene.

```sh
blender -b examples/scenes/Pilot-Face.blend --disable-autoexec --python-exit-code 1 -P scripts/bake_blender.py -- take-demo take-demo/Speaking.blend --trim
```

### Use a different recording

Start with a clean, single-speaker, 16-bit PCM WAV. For compressed formats, install FFmpeg separately. The Windows bundle includes [Rhubarb Lip Sync 1.14.0](https://github.com/DanielSWolf/rhubarb-lip-sync/releases/tag/v1.14.0). For a source checkout, use the matching Rhubarb release for your OS and point `RHUBARB_PATH` at its executable. Keep its `res` directory alongside it.

```sh
python scripts/speech_sync.py my-line.wav take-01 --style curious --acting 0.45
```

| To adjust the result | Option |
| --- | --- |
| Guide English speech recognition | `--transcript line.txt` |
| Use language-independent sound recognition | `--language phonetic` |
| Keep existing non-speech acting | `--acting 0` |
| Use a rig with `viseme_PP` and `viseme_aa` shapes | `--profile visemes` |
| Change expression during a line | `--beats examples/dialogue/beats.json` with timings edited for your recording |

The generator uses speech cues, pauses and emphasis. You direct the emotion through style and timed changes. Check fast consonants, lip closures and gaze on your own rig. [All speech options](references/speech.md)

## Build and test

```sh
python scripts/build_addon.py
python -m unittest discover -s tests -v
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/blender_smoke.py
```

The first command creates a new portable Blender add-on under `dist/`. Use `--windows` to bundle the local Windows recognizer when its files are present.

[Release notes](references/release.md) · [Third-party notices and sample voice credits](THIRD_PARTY.md)
