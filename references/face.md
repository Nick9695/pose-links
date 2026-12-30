# Face performance

Use the character's own rig when it has controls. Inspect the active mesh, relative shape keys, bone constraints, eye parenting, drivers, action slots, NLA and character-local axes. Find the neutral expression and the eye and mouth extremes. Keep the primary file and actions intact. Use a separate working copy for new animation.

## Select the controls

- **Pilot Face or Pilot Acting**. Select the dark visor named PL Face, or use Select Face from a connected wrist. Its 44 custom properties drive the visor artwork through native Blender drivers. In Object Mode use Object Properties → Custom Properties even without the add-on. The original Pilot and Pilot Hands files have fixed optics. Open the face edition for the articulated display.
- **Other mesh with facial shape keys**. Select the mesh itself. The helper recognizes common ARKit-style names, including eyeBlinkLeft, eyeBlink_R, browInnerUp, jawOpen and mouthSmileLeft. It uses existing editable relative keys, with no body rig requirement. Check available controls with face_channels. Check neutral values and direction before using presets. The adapter assumes conventional zero-neutral, positive-expression values. Driven, muted, linked and unmatched keys are skipped. Shared mesh data affects every instance. Make it single-user on the working copy before independent acting. Avoid editing a character with competing NLA or rig controls through raw shape keys.
- **Custom face rig or bare mesh**. Map the real controllers instead of guessing. For rigging work, fit eye pivots to eyeball centers, use a shared focus target plus per-eye corrections and separate upper and lower lid shapes following the globe. Fit brow inner, arch and tail separately. Separate the jaw hinge from lip seal and corner motion. Check left and right corrective shapes, teeth, tongue and cheek volume. If the face is a static texture or rigid plate, it needs new geometry, artwork or facial shapes before a slider can move it. The panel does not create these automatically.

For the UI use the enabled Pose Links add-on or run engines/blender/pose_links.py once in Blender's Text Editor, then N → Pose Links → Face. A preset applies immediately at the chosen strength. It replaces expression values and preserves gaze and blink channels, except Neutral, which resets everything supported. Key changes explicitly before scrubbing. Use region reset and region key for focused edits or hover one slider and press I. Key Face Only records all recognized channels on the active object. Key Entire Pose on a linked body also includes its Pilot visor.

## Pilot controls

Left and right are the character's. A front view reverses them on screen. Zero is neutral. Hold Shift while dragging for finer changes.

| Region | How to use it |
| --- | --- |
| Gaze | Look X and Y aim both eyes. Positive X is toward the character's left. Positive Y looks up. Converge brings both pupils inward. Aim X and Y on each side offset that eye. Pupil adjusts each diameter. Check lid tracking at the extremes. |
| Lids | Blink closes both eyes. Blink.L and Blink.R add independent closure up to the fully shut position. Upper Lid, Lower Lid and Squint change aperture on each side. At full closure the lid edges meet. Reduce shared Blink to reopen one eye. |
| Brows | Shape the inner end, arch and outer end separately on each side. Knit brings the inner end down and in. For a subtle thought, lift only one inner end first. |
| Cheeks | Cheek raises the lower lid and cheek arc. Blush controls the three warm accents on each side. Offset these slightly after a smile. |
| Mouth | Jaw Open creates the gap. Seal closes it even with the jaw down. Jaw Shift, Pucker, Lip Press and Cupid Bow shape the contour. Signed Smile controls each corner up or down. Stretch changes each side's width. Upper Lip and Lower Lip adjust each half independently and roll together on a sealed mouth. The teeth and tongue follow the aperture. |

## Timing and checks

Start with 0.05 to 0.20 strength for a restrained expression. Let gaze lead a head turn and let the mouth react after the gaze lands. Stagger sides by one or two frames where appropriate. Avoid continual random movement. Preserve the character's focal point between beats. Prefer a single motivated blink to regular cycling.

Blink buttons immediately write keys from the current frame and may replace keys on the same channels at those frames. Choose L, Both or R. Closure is the fraction of the remaining opening to close. Default timing is roughly two frames closing, one held, four reopening at 24 fps. Custom timing uses exact frame counts. Make sure a blink fits the shot, starts from the desired aperture and does not cross an existing blink. Confirm the eye returns to its starting value.

For scripted work inside Blender, with skill_dir set to the skill folder as a pathlib.Path, use the helper without registration.

```python
import bpy, runpy
pl = runpy.run_path(str(skill_dir / "engines" / "blender" / "pose_links.py"))
face = bpy.context.active_object
print(list(pl["face_channels"](face)))
# On a fresh Pilot take, key an asymmetric brow lift at the current frame.
face["Inner Brow.L"] = 0.12
face["Outer Brow.L"] = 0.04
face.update_tag()
bpy.context.view_layer.update()
pl["key_face"](face, "Brows")
# Only when the shot calls for a partial blink at this frame
pl["blink_keys"](face, "Both", strength=0.62, timing=(2, 1, 4))
```

Check a slight glance, one eye closing, both lids meeting on a down-look, an asymmetric brow, lip seal over an open jaw, a rounded mouth and a one-sided smile. Sample frames before, during and after keys. Inspect the face close up and at intended delivery size, including a three-quarter view. Verify the hands and body remain unchanged for a face-only edit. Keep a clean posing file separate from a requested keyed performance. Avoid claiming speech sync without a timed dialogue source.
