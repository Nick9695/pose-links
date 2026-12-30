# Pose Links 4.0.0

This release brings body posing, finger animation, facial acting and automatic lip sync together in one [agent skill](../SKILL.md).

## Choose a download

[Open the release page](https://github.com/Nick9695/pose-links/releases/tag/v4.0.0) for the full Windows package, two Blender add-ons, an animated scene and checksums.

- **Pose-Links-4.0.0.zip** includes all five Pilot scenes, sample voice and timings, source code, engine adapters and the Windows speech runtime. Extract the folder before using the command-line tools.
- **Pose-Links-Blender-Windows.zip** installs the Blender panel and the Windows speech runtime together.
- **Pose-Links-Blender.zip** installs the portable Blender panel. Supply a compatible Rhubarb executable for new recordings or reuse existing mouth timings.
- **Pilot-Speaking.blend** has the voice and facial animation packed into a single scene. Press Space in Blender to play it.
- **Source code** includes the project, examples and tests. The recognizer executable and model are distributed separately from the Git history.

## Highlights

- Drag wrists, feet, hips and bend targets on compatible humanoid rigs.
- Shape individual fingers through 50 controls on the Pilot hands.
- Control eye direction, pupil size, asymmetric blinks, brows, cheeks and mouth contours through 44 visor properties.
- Create editable speech animation from one speaker and adjust expression changes with time-stamped beats.
- Reuse the same take in Unity and Unreal Engine with configurable target names.

## Verification

The portable test suite covers timing, mouth closures, output profiles, sample reproduction, invalid input and Blender add-on packaging. The Blender smoke test opens all five scenes and checks the rig, fingers, facial controls, keyed animation and packed audio.

Unity playback logic was exercised in a C# harness. The Unreal Engine 5.9 plugin was compiled and linked. Playback on a target character in those editors still needs project-specific testing.

See [the README](../README.md) for reproduction commands and [the notices](../THIRD_PARTY.md) for credits.
