# Unity facial playback

1. Compile a take with the speech helper. Copy engines/unity/PoseLinksPlayer.cs into an Assets scripts folder, then import voice.wav and performance.json as an AudioClip and TextAsset. Keep duration and leading silence unchanged. Use a PCM or decompressed clip for sample-accurate seeking.
2. Add PoseLinksPlayer to the actor. Assign the face SkinnedMeshRenderer, a dedicated AudioSource with the matching clip, and the performance TextAsset. Disable Play On Awake if using Play On Start. Otherwise call PlayDialogue() from the dialogue controller.
3. Inspect the Console mapping count. Map channel names to exact mesh names in Remap. A blank destination skips the channel. The first mapping to a target wins. Confirm jawOpen and the lip shapes or use the visemes profile. Set Max Weight to the model's full-scale value. Default is 100.
4. Playback uses AudioSource.timeSamples divided by the clip frequency and updates after normal animation in LateUpdate. For a separate timeline call LoadTrack(), then EvaluateAtSeconds(seconds) from its clock with no competing AudioSource playing. Call ResetFace() on stop. Positive Offset Seconds advances the face. Avoid two scripts writing the same shapes.
5. Test start, pause, seek, replay and end in Play mode. Check jaw closure, left vs right, gaze, blink, resets and character LOD. Confirm expressions are not overwritten by an Animator layer. Verify on the project's target platform.

For non-speech poses, keep the project's humanoid Avatar and controller. Reuse existing animation rig constraints or the project's IK pass, hand and foot goals and elbow and knee hints. Inspect finger transforms through the actual Avatar map. Key local joint rotations on a duplicate clip, check mirror axes and use Avatar Masks when layering. This component handles blend shapes only. It does not import Blender constraints or create body bones.

API references include [AudioSource.timeSamples](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/AudioSource-timeSamples.html) and [SetBlendShapeWeight](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/SkinnedMeshRenderer.SetBlendShapeWeight.html).
