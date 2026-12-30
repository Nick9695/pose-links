"""Run from the root with blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/blender_smoke.py"""
from pathlib import Path
import sys
import bpy
import json

root = Path(__file__).absolute().parents[1]
scenes = root / "examples/scenes"
dialogue = root / "examples/dialogue"
sys.path.insert(0, str(root / "engines/blender"))
sys.dont_write_bytecode = True
import pose_links as pl


def load(name):
    bpy.ops.wm.open_mainfile(filepath=str(scenes / (name + ".blend")), use_scripts=False)
    assert all(p.startswith("//") for p in bpy.utils.blend_paths() if p)
    return bpy.data.objects["Pilot"]


def check_rig():
    rig = load("Pilot")
    h = pl.controls(rig)
    foot = rig.pose.bones["foot.L"].head.copy()
    elbow = rig.pose.bones["forearm.L"].head.copy()
    h["hand.L"].location.z -= .13
    bpy.context.view_layer.update()
    assert (rig.pose.bones["forearm.L"].head - elbow).length > .01
    assert (rig.pose.bones["foot.L"].head - foot).length < .001


def check_hands():
    rig = load("Pilot-Hands")
    h = pl.controls(rig)
    for side in "LR":
        pl.hand_pose(h["hand." + side], "Open")
    neutral = {bone.name: bone.tail.copy() for bone in rig.pose.bones}
    for side in "LR":
        hand = h["hand." + side]
        assert len(pl.finger_props(hand)) == 25
        for prop in pl.finger_props(hand):
            hand[prop] = .5
            hand.update_tag()
            bpy.context.view_layer.update()
            digit = prop.split()[0].lower()
            moved = [b.name for b in rig.pose.bones if (b.tail - neutral[b.name]).length > .00001]
            assert moved and all(n.startswith("f_" + digit + ".") and n.endswith("." + side)
                                 for n in moved), (prop, moved)
            pl.hand_pose(hand, "Open")


def check_expression():
    load("Pilot-Acting")
    face = bpy.data.objects["PL Face"]
    scene = bpy.context.scene
    scene.frame_set(60)
    assert face["Blink"] > .99
    scene.frame_set(145)
    assert face["Blink.L"] > .99 and face["Blink.R"] < .01


def check_speech():
    load("Pilot-Face")
    face = bpy.data.objects["PL Face"]
    assert len(pl.face_channels(face)) == 44
    data = json.loads((dialogue / "performance.json").read_text(encoding="utf-8"))
    first, last, count = pl.bake_speech(face, data, dialogue / "voice.wav", 9)
    assert (first, last, count) == (9, 173, 32)
    load("Pilot-Speaking")
    scene = bpy.context.scene
    strips = scene.sequence_editor.strips
    assert strips[0].sound.packed_file.data == (dialogue / "voice.wav").read_bytes()
    face = bpy.data.objects["PL Face"]
    scene.frame_set(27)
    assert face["Seal"] > .99 and face["Jaw Open"] < .01
    scene.frame_set(65)
    assert face["Pucker"] > .6
    scene.frame_set(155)
    assert face["Jaw Open"] < .01 and face["Smile.L"] > .3


pl.register()
try:
    check_rig()
    check_hands()
    check_expression()
    check_speech()
    print("Pose Links / all five example scenes passed")
finally:
    pl.unregister()
