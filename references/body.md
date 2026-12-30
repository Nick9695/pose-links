# Blender body and hand controls

## Choose the connection

Inspect the selected model or file before changing it. Work on a new file beside the requested deliverable or in the output directory. Preserve the source and any existing actions. For multiple characters, identify the requested rig by its mesh bindings and hierarchy. Avoid guessing from size alone.

- **Existing controllers** including Rigify and Auto-Rig Pro. Identify the rig's hand and foot IK targets, poles, pelvis control and IK/FK switches. Use its own snap tools to match the evaluated pose before switching, verify the result, and expose the relevant controls. Avoid layering IK on deform bones. If the matching rig tools are missing, describe the specific missing capability.
- **Simple humanoid armature** including common Mixamo, Blender and Unreal-style names. Use [pose_links.py](../engines/blender/pose_links.py) on a local, editable, unconstrained copy. It requires the hips and four chains of three bones each. The two limb segments must meet and lead directly to the hand or foot. The shoulder and thigh chains must descend from the hips. Intermediate twist chains, connected hips, active rig animation, rig drivers or nonuniform world scale need review first. Never clear existing animation to pass the check.
- **Bare mesh or separate body parts.** When rigging is requested, first fit joints at the anatomical pivots, with a small bend toward each pole. Bind deformable parts through an armature modifier and vertex groups. Parent rigid components to their respective bones with world transforms preserved. Test deformation before adding handles. If the mesh is unavailable or landmarks are ambiguous, request the missing model or specific joint information.
- **Animation already exists.** For cleanup, edit a duplicate action on the existing controls. Preserve contact intervals, timing and intentional holds. For new controls on an animated FK character, use a separate unanimated working rig and sample the source's evaluated world-space joints into the targets, hips and poles. Check torso and root motion separately. The helper does not retarget clips automatically.

## Build and pose

Run the helper inside Blender. Resolve its path relative to this skill. No add-on installation is required for scripted use. The example assumes an identified armature in Object Mode.

```python
import bpy, runpy
pl = runpy.run_path(str(skill_dir / "engines" / "blender" / "pose_links.py"))
rig = bpy.data.objects[rig_name]
print(pl["resolve"](rig))
handles = pl["build"](rig, follow=0.0, forward=(0, -1, 0))
bpy.context.view_layer.update()
print(pl["reach_errors"](rig))
```

If already connected, retrieve `pl["controls"](rig)`. For unusual names pass `mapping={"hips": "RootPelvis", "shin.L": "LeftTibia"}` to both resolve and build, replacing values with verified bone names. Semantic keys are `hips` and `upper_arm`, `forearm`, `hand`, `thigh`, `shin`, `foot` with `.L` or `.R`. L and R are the character's sides. Inspect the face, knees and toes to confirm the armature-space forward vector for straight limbs. The default assumes Z up and facing negative Y. Bent chains use their current bend plane.

For interactive setup, run the script once in Blender's Text Editor, or use the enabled Pose Links add-on if present. In Object Mode select the armature, then **N → Pose Links → Check Connections → Connect Pose Handles**. Check verifies mapping and structure. Connect also tests initial alignment. Reopen a clean copy if setup fails.

- Use **G** to move a wrist sphere, ankle box or hip belt. Use **R** on a wrist or ankle to orient the hand or shoe. Drag a diamond to aim the elbow or knee. Keep it away from the straight line through the limb.
- Feet hold world-space targets while the hips move. Keep the ankle reachable and verify the sole. If a target is too far, bring it closer or lower the hips. For a step, animate the foot box through lift, swing and contact.
- Hand pull starts at zero. Try 0.1 to 0.2 per hand for subtle body follow. It adds a fraction of hand displacement since setup to hip translation. Recheck both feet after changing it. These are world-space handles. Moving only the armature object will separate it from them.
- To animate, use **Key Entire Pose** at successive frames. Use **Show Path** on selected controls, change the handle at a frame, key again and refresh the path. **Smooth Active Path on Copy** filters interior location keys of a single hand, hip or pole action and retains the original action. It skips feet. Check timing, arcs and contacts after smoothing. Save before **Remove Links**, which removes the generated controls and their live pose.

## Fingers and gestures

For detailed hands, inspect each phalanx chain and its actual mesh binding. Prefer native finger controls on existing production rigs. If a glove is rigid, explain the need for geometry and joint weights. When modeling or rigging is requested, separate or articulate the digits, fit the joints, and bind the pieces before testing the controls.

On simple rigs, `build` also looks for thumb, index, middle, ring and pinky chains, including common names like `mixamorig:LeftHandIndex1`, `f_index.01.L` and `index_01_l`. Each recognized chain needs three sequential unconstrained bones under the wrist. Confirm which digits were linked by checking `pl["finger_props"](handles["hand.L"])` and the right wrist. Missing chains are skipped. Existing body-only links can use **Connect Missing Finger Chains** or `pl["attach_fingers"](rig)` without rebuilding the body.

For custom names or two-bone digits, supply `finger_map={"thumb.L":["LeftThumbBase","LeftThumbTip"]}` to build or `mapping=...` to attach_fingers. List bones from base to tip. Use an empty list to skip a digit. To infer the palm plane, the helper uses at least two non-thumb finger bases and rest directions. Check both palms with a small curl. If the normal is ambiguous or reversed, use `palms={"L":(0,0,-1)}` with the actual inward curl direction in armature rest space. Provide at least one non-thumb reference finger. Test revised mappings on a clean copy before animation. Attach only fills wrists without finger controls.

Select **PL hand.L** or **PL hand.R** in Object Mode. Use **N → Pose Links** for the hand panel, or **Object Properties → Custom Properties** for direct access without the add-on.

- Use **Open**, **Relax**, **Fist**, **Point**, **Peace** or **Thumb out** as a starting pose. A preset resets the selected wrist's digit values. The wrist orientation stays fixed. Turn it separately for a thumbs-up.
- Adjust Curl for a whole digit. Choose it under **Fine tune** for Spread (Oppose on the thumb) and joint offsets 1 through 3, from base to tip. Zero curl and change just one joint for an isolated bend. Negative offsets reduce a curl. Check fingertip contact from two angles, especially the thumb crossing a fist. There is no collision solver.
- **Key Fingers Only** records all linked digits on the selected hand. **Key Entire Pose** includes both hands and the body. For just one animated channel, hover the desired slider and press **I**. Check neighbor digits, the opposite wrist and pre-existing contact poses.

For scripted edits use the visible wrist properties. Avoid keying generated hidden helper objects.

```python
w = pl["controls"](rig)["hand.L"]
pl["hand_pose"](w, "Open")
w["Index 2"] = 0.55
w["Index 3"] = 0.3
w.update_tag()
bpy.context.view_layer.update()
# Only when animation is requested
pl["key_fingers"](w)
```

## Verify the handoff

Compare evaluated joints, bone lengths, skin or rigid attachments, and the starting silhouette before and after setup. Move each wrist a short distance inward, lower the hips and check both ankles and the lowest shoe points. Restore the intended pose. Sample contact frames and extremes for animation. Inspect a preview for flips, clipping and weight problems. Report measured misses relative to character size. Reopen the saved copy to confirm the constraints and selection work.

Save the editable .blend with a useful handle selected and the character framed. Keep controls out of renders. For a requested game export, bake evaluated motion to a duplicate skeleton, exclude helper meshes and verify a reimport. Provide the file, the first handle to try and any limits specific to the model. Distinguish testing on a sample from testing on the user's actual rig.
