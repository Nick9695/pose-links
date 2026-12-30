# Blender

Use a saved working copy. For a script-driven run use Python 3.9+ to compile the audio, then Blender's own interpreter to bake it. The batch command needs no add-on installation.

```sh
python scripts/speech_sync.py "line.wav" take01 --style curious --acting 0.4
blender -b "Pilot-Face.blend" --disable-autoexec --python-exit-code 1 -P scripts/bake_blender.py -- take01 "Speaking.blend" --face "PL Face" --start 1 --trim
```

Replace the face name with the exact object name. The destination must be new. Start is measured in scene frames. Trim sets the playback range to the take. Omit it to preserve the existing range and extend the end if needed. The script bakes to the scene frame rate, adds a sound strip on a free channel, and packs the audio. Use 24 fps or higher for rapid speech. A large clip may take time.

## Interactive route

Use the separate Pose Links Blender ZIP via Preferences → Add-ons → Install from Disk, then enable Pose Links. Keep one version active. The Windows ZIP includes Rhubarb. The source add-on accepts a local Rhubarb path or an already compiled performance.json with voice.wav beside it. In the portable skill, the engine source is engines/blender/pose_links.py. Its pose-only tools can also be loaded once from the Text Editor. Use the complete add-on ZIP or batch command for speech.

Select the Pilot visor or a mesh with editable facial shape keys in Object Mode. Move to the first speech frame. Open N → Pose Links → Dialogue → Sync Audio or Take JSON. In the file browser set expression and acting, uncheck English for phonetic recognition, or enable visemes for a matching mesh. For JSON, the take already contains timing and style. Use separate strips per speaker and check existing scene sound for doubling.

Baking creates a new action. If an action already exists on the target, a copy is used and the original is retained with a fake user. On the copy, all driven channel curves are replaced across the action, including outside this take. For several lines, compile one continuous dialogue stem or combine separate takes in the NLA editor. The helper declines shared shape-key meshes, active NLA tracks and complex action slots. Unrelated hand controls stay on their original objects. Work from neutral gaze and blink channels to avoid compound closures or doubled gaze. Check that the sound strip is audible and that a render shows the camera view.

For Pilot use the face profile. On other rigs jawOpen or a compatible speech viseme must be editable. Name matching ignores punctuation and case and supports common Left/Right and L/R suffixes. A custom face rig needs its own mapping. Preserve artist controls. A packed voice and editable keys work after reopening without the add-on. The browser, playback and add-on install steps depend on the local Blender version.
