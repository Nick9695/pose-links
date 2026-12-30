bl_info = {
    "name": "Pose Links",
    "author": "Pose Links",
    "version": (4, 0, 0),
    "blender": (4, 2, 0),
    "location": "3D View > Sidebar > Pose Links",
    "description": "Sync speech and pose faces, fingers and bodies",
    "category": "Rigging",
}

import re
import uuid
import bpy
from math import pi, sin, cos, atan2
from mathutils import Vector, Matrix, Quaternion

TAG = "pl_owner"
ROLE = "pl_role"
PREFIX = "Pose Links / "
SIDES = ("L", "R")
CHAINS = (("arm", "upper_arm", "forearm", "hand", "elbow"),
          ("leg", "thigh", "shin", "foot", "knee"))
ALIASES = {
    "upper_arm": ("upperarm", "arm", "uparm"),
    "forearm": ("forearm", "lowerarm", "loarm"),
    "hand": ("hand", "wrist"),
    "thigh": ("thigh", "upleg", "upperleg"),
    "shin": ("shin", "leg", "lowerleg", "calf"),
    "foot": ("foot", "ankle"),
}
def norm(name):
    key = re.sub('[^a-z0-9]', '', name.lower().split(':')[-1])
    return re.sub('^mixamorig[0-9]*', '', key)


def resolve(rig, mapping=None):
    """Return unique semantic names. Never choose by substring or bone order."""
    if not rig or rig.type != 'ARMATURE':
        raise ValueError("Select the character armature in Object Mode")
    names = {b.name: norm(b.name) for b in rig.pose.bones}
    keys = {"hips": {"hips", "pelvis", "hip"}}
    for side, long in zip(SIDES, ("left", "right")):
        for part, synonyms in ALIASES.items():
            keys[part + "." + side] = {n for a in synonyms for s in (side.lower(), long)
                                        for n in (s + a, a + s)}
    mapping = mapping or {}
    if set(mapping) - set(keys):
        raise ValueError("Unknown mapping keys " + str(set(mapping) - set(keys)))
    out, problems = {}, []
    for key, options in keys.items():
        matches = ([mapping[key]] if key in mapping and mapping[key] in names
                   else [] if key in mapping else [n for n, k in names.items() if k in options])
        if len(matches) == 1:
            out[key] = matches[0]
        else:
            problems.append(key + (" ambiguous" if matches else " missing"))
    if problems:
        raise ValueError("Check rig mapping / " + ", ".join(problems))
    if len(set(out.values())) != len(out):
        raise ValueError("Each link must use a distinct bone")
    return out


def preflight(rig, mapping=None):
    if not rig or rig.type != 'ARMATURE':
        raise ValueError("Select a humanoid armature")
    if rig.get(TAG):
        raise ValueError("Already connected. Select a handle or remove links first")
    if rig.library or rig.data.library or rig.override_library:
        raise ValueError("Use a local editable copy of this rig")
    if rig.data.pose_position != 'POSE':
        raise ValueError("Switch the armature to Pose Position")
    if rig.data.get('rig_id') or any(b.name.startswith('MCH-') for b in rig.pose.bones):
        raise ValueError("Control rig detected. Use its native IK controls")
    scale = rig.matrix_world.to_scale()
    if min(scale) <= 0 or max(scale) / min(scale) > 1.001 or rig.matrix_world.determinant() <= 0:
        raise ValueError("Needs positive uniform world scale")
    ad = rig.animation_data
    if ad and (ad.action or len(ad.nla_tracks) or len(ad.drivers)):
        raise ValueError("Animated or driven rig. Set up a clean duplicate before adding IK")
    m = resolve(rig, mapping)
    bones = {k: rig.pose.bones[v] for k, v in m.items()}
    for b in rig.pose.bones:
        if b.constraints and (b.name in m.values() or any(c.type in {'IK','SPLINE_IK'} for c in b.constraints)):
            raise ValueError("Existing constraints on " + b.name + ". Check native controls")
    if bones['hips'].bone.use_connect:
        raise ValueError("Hips must be free to translate relative to their parent")
    for s in SIDES:
        for kind, a, b, c, _ in CHAINS:
            u, v, w = [bones[k + "." + s] for k in (a, b, c)]
            if v.parent != u or w.parent != v or bones['hips'] not in u.parent_recursive:
                raise ValueError("Check parent chain to hips for " + w.name)
            tol = (u.length + v.length) * .001
            if min(u.length, v.length) <= tol or (u.tail-v.head).length > tol or (v.tail-w.head).length > tol:
                raise ValueError("Gaps or short bones at " + w.name)
            if (v.tail-u.head).length < tol:
                raise ValueError("Unfold limb before setup / " + w.name)
    return bones


def controls(rig):
    uid = rig.get(TAG)
    return {o[ROLE]: o for o in bpy.data.objects if uid and o.get(TAG) == uid and ROLE in o}


def remove_links(rig):
    uid = rig.get(TAG)
    if not uid:
        return
    if any(o != rig and o.type == 'ARMATURE' and o.get(TAG) == uid for o in bpy.data.objects):
        raise ValueError("Duplicate rig ID. Isolate the original before removing links")
    for b in rig.pose.bones:
        for c in list(b.constraints):
            if c.name.startswith(PREFIX) and c.target and c.target.get(TAG) == uid:
                b.constraints.remove(c)
    for o in list(controls(rig).values()):
        data = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if data and not data.users and data.get(TAG) == uid:
            bpy.data.meshes.remove(data)
    for col in list(bpy.data.collections):
        if col.get(TAG) == uid and not col.objects and not col.children:
            bpy.data.collections.remove(col)
    del rig[TAG]
    bpy.context.view_layer.update()


def handle(col, role, mat, radius, shape='ball'):
    uid = col[TAG]
    verts, edges = [], []
    def loop(points):
        n = len(verts)
        verts.extend(tuple(radius * x for x in p) for p in points)
        edges.extend((n+i,n+(i+1)%len(points)) for i in range(len(points)))
    if shape == 'diamond':
        loop([(1,0,0),(0,0,1),(-1,0,0),(0,0,-1)])
        loop([(0,1,0),(0,0,1),(0,-1,0),(0,0,-1)])
    elif shape == 'box':
        for y in (-.68,.68):
            loop([(x,y,z) for x,z in [(-1,-.72),(1,-.72),(1,.72),(-1,.72)]])
        edges.extend((i, i+4) for i in range(4))
    elif shape == 'belt':
        for z in (-.09,.09):
            loop([(cos(i*pi/24), .76*sin(i*pi/24),z) for i in range(48)])
    elif shape == 'ball':
        for j in range(3):
            pts = [(cos(i*pi/16),sin(i*pi/16),0) for i in range(32)]
            loop([p[j:]+p[:j] for p in pts])
    data = None
    if verts:
        data = bpy.data.meshes.new("PL " + role)
        data[TAG] = uid
        data.from_pydata(verts,edges,[])
        data.update()
    obj = bpy.data.objects.new("PL " + role, data)
    col.objects.link(obj)
    obj[TAG], obj[ROLE] = uid, role
    obj.show_in_front = True
    obj.hide_render = True
    obj.display_type = 'WIRE'
    obj.color = ((.06,.55,1,1) if role.endswith(".L") else
                 (1,.15,.07,1) if role.endswith(".R") else (1,.64,.04,1))
    obj.rotation_mode = 'XYZ'
    obj.matrix_world = mat
    obj.lock_scale = (True,)*3
    if shape in ('diamond','belt','hidden'):
        obj.lock_rotation = (True,)*3
    if shape == 'hidden':
        obj.empty_display_size = .001 * radius
        obj.hide_select = True
        obj.hide_set(True)
    return obj


def link(owner, ctype, obj):
    c = owner.constraints.new(ctype)
    c.name = PREFIX + obj[ROLE]
    c.target = obj
    return c


def projected(v, axis):
    return v - axis * v.dot(axis)


def signed(a, b, axis):
    return atan2(axis.dot(a.cross(b)), a.dot(b))


DIGITS = ('thumb', 'index', 'middle', 'ring', 'pinky')
BENDS = (77, 95, 65)
POSES = {
    # Digit order is thumb to pinky. Second tuple controls spread and thumb opposition.
    'Open': ((0,0,0,0,0), (0,0,0,0,0)),
    'Relax': ((.22,.19,.26,.33,.41), (.28,.12,0,-.08,-.2)),
    'Fist': ((0,.96,.97,.98,.98), (1,0,0,0,0)),
    'Point': ((0,0,.98,.97,.98), (1,0,0,0,0)),
    'Peace': ((0,0,0,.96,.96), (1,.63,-.52,0,0)),
    'Thumb out': ((0,.96,.97,.98,.98), (0,0,0,0,0)),
}


def finger_chains(rig, hand, side, mapping):
    """Match complete chains only. Use rest positions to establish the palm plane."""
    chains = {}
    for digit in DIGITS:
        key = digit+'.'+side
        if key in mapping:
            names = mapping[key]
            if not names:
                continue
            if len(names) not in (2,3) or any(n not in rig.pose.bones for n in names):
                raise ValueError("Check finger mapping for "+key)
            seq = [rig.pose.bones[n] for n in names]
        else:
            aliases = (digit,'little') if digit=='pinky' else (digit,)
            seq = []
            for j in (1,2,3):
                tokens = {x+a+str(j).zfill(p) for x in ('','hand','f','finger')
                          for a in aliases for p in (1,2,3)}
                patterns = {n for x in tokens for s in (side.lower(),'left' if side=='L' else 'right')
                            for n in (s+x,x+s)}
                matches = [b for b in rig.pose.bones if norm(b.name) in patterns and hand in b.parent_recursive]
                if len(matches) != 1:
                    break
                seq.append(matches[0])
            if len(seq) != 3:
                continue
        if (hand not in seq[0].parent_recursive or
                any(b.parent!=a for a,b in zip(seq,seq[1:])) or
                any(b.constraints or b.bone.length<=0 or not b.bone.use_inherit_rotation for b in seq)):
            if key in mapping:
                raise ValueError("Check finger parenting and constraints for "+key)
            continue
        chains[digit] = seq
    return chains


def finger_axes(chains, side, override=None):
    fingers = [seq[0].bone for name,seq in chains.items() if name!='thumb']
    if override is not None:
        normal = Vector(override).normalized()
    elif len(fingers)>=2:
        across = (fingers[0].head_local-fingers[-1].head_local).normalized()
        along = sum(((b.tail_local-b.head_local).normalized() for b in fingers),Vector()).normalized()
        normal = across.cross(along) * (1 if side=='L' else -1)
    else:
        return None
    if normal.length < .35:
        return None
    normal.normalize()
    if len(fingers)>=2:
        across = (fingers[0].head_local-fingers[-1].head_local).normalized()
    elif fingers:
        across = (fingers[0].tail_local-fingers[0].head_local).normalized().cross(normal)
        if side=='R':
            across.negate()
    else:
        return None
    return normal, projected(across, normal).normalized()


def finger_props(wrist):
    return [k for k in wrist.keys() if k.split(' ')[0].lower() in DIGITS and ' ' in k]


def slider(obj, key, low, high, help_text):
    obj[key] = 0.0
    obj.id_properties_ui(key).update(min=low,max=high,soft_min=low,soft_max=high,
                                     default=0.0, precision=2, description=help_text)


def finger_motor(col, bone, wrist, role, direction, degrees, props):
    # The helper's WORLD rotation is applied as an additive bone-local rotation.
    # This leaves the original bone channels, roll and hand IK untouched.
    axis = bone.bone.matrix_local.to_quaternion().inverted() @ direction.normalized()
    motor = handle(col, 'digit.'+role, Matrix.Identity(4), .01, 'hidden')
    motor.rotation_mode = 'AXIS_ANGLE'
    motor.rotation_axis_angle = (0,*axis)
    drv = motor.driver_add("rotation_axis_angle",0).driver
    for i, prop in enumerate(props):
        v = drv.variables.new()
        v.name = ('amount','trim')[i]
        v.type = 'SINGLE_PROP'
        v.targets[0].id = wrist
        v.targets[0].data_path = '["'+prop+'"]'
    val = 'min(1.0,max(-0.1,amount+trim))' if len(props)==2 else 'amount'
    drv.expression = f'{degrees*pi/180:.10f}*{val}'
    c = link(bone,'COPY_ROTATION',motor)
    c.owner_space = 'LOCAL'
    c.mix_mode = 'AFTER'


def attach_fingers(rig, mapping=None, palms=None):
    """Add missing hand controls on connected rigs. Return newly linked digit count."""
    h = controls(rig)
    mapping, palms = mapping or {}, palms or {}
    if not h or rig.library or rig.data.library or rig.override_library:
        raise ValueError("Connect an editable local armature first")
    if set(mapping)-{d+'.'+s for d in DIGITS for s in SIDES} or set(palms)-set(SIDES):
        raise ValueError("Check digit mapping or palm side")
    if any(a!=rig and a.type=='ARMATURE' and a.get(TAG)==rig[TAG] for a in bpy.data.objects):
        raise ValueError("Duplicate rig ID. Isolate the original before adding fingers")
    col = next((c for c in bpy.data.collections if c.get(TAG)==rig[TAG]),None)
    if not col:
        raise ValueError("Missing controls collection")
    plans = []
    used = set()
    for side in SIDES:
        w = h.get('hand.'+side)
        if not w or finger_props(w):
            continue
        hands = [b for b in rig.pose.bones if any(c.type=='COPY_ROTATION' and
                 c.name.startswith(PREFIX) and c.target==w for c in b.constraints)]
        if len(hands)!=1:
            continue
        chains = finger_chains(rig,hands[0],side,mapping)
        axes = finger_axes(chains,side,palms.get(side))
        if not axes:
            continue
        normal, across = axes
        for digit, seq in chains.items():
            thumb = digit=='thumb'
            for i,b in enumerate(seq):
                if b.name in used:
                    raise ValueError("Duplicate digit mapping at "+b.name)
                used.add(b.name)
                along = (b.bone.tail_local-b.bone.head_local).normalized()
                curl = along.cross((-across + .25*normal) if thumb else normal)
                spread = along.cross(normal if thumb else across)
                if curl.length < .1 or (not i and spread.length<.1):
                    break
            else:
                plans.append((w,side,digit,seq,normal,across))
    for w,side,digit,seq,normal,across in plans:
        title = digit.title()
        thumb = digit=='thumb'
        bend,fan = title+' Curl',title+' Spread'
        slider(w,bend,0.0,1.0,'Bend the whole '+digit)
        slider(w,fan,-1.0,1.0,'Oppose the thumb across the palm' if thumb else 'Fan toward the thumb or pinky')
        for i,b in enumerate(seq):
            along = (b.bone.tail_local-b.bone.head_local).normalized()
            if i==0:
                finger_motor(col,b,w,'fan.'+digit+'.'+side,along.cross(normal if thumb else across),
                             72 if thumb else 18,[fan])
            trim = title+' '+str(i+1)
            slider(w,trim,-1.0,1.0,'Adjust this joint independently of the whole finger')
            finger_motor(col,b,w,digit+'.'+str(i+1)+'.'+side,
                         along.cross((-across+.25*normal) if thumb else normal),
                         (39,53,60)[i] if thumb else BENDS[i],[bend,trim])
        w.update_tag()
    bpy.context.view_layer.update()
    return len(plans)


def hand_pose(wrist, name):
    if name not in POSES or not finger_props(wrist):
        raise ValueError("Select a connected wrist and a valid hand pose")
    curls, spreads = POSES[name]
    for i,digit in enumerate(DIGITS):
        label = digit.title()+' '
        for key in finger_props(wrist):
            if key.startswith(label):
                wrist[key] = float(curls[i] if key.endswith('Curl') else spreads[i] if key.endswith('Spread') else 0)
    if name in ('Point','Fist','Peace') and 'Thumb 2' in wrist:
        wrist['Thumb 2'] = {'Point':.18,'Fist':.12,'Peace':.33}[name]
        if 'Thumb 3' in wrist:
            wrist['Thumb 3'] = .72
    wrist.update_tag()
    bpy.context.view_layer.update()


def key_fingers(wrist):
    for k in finger_props(wrist):
        wrist.keyframe_insert(data_path='["'+k+'"]',group=k.split(' ')[0])




def build(rig, mapping=None, follow=0.0, forward=(0,-1,0), fingers=True, finger_map=None, palms=None):
    """Attach controls at the current pose. Forward is in armature space."""
    if bpy.context.mode != 'OBJECT':
        raise ValueError("Use Object Mode for setup")
    bpy.context.view_layer.update()
    bones = preflight(rig, mapping)
    world = rig.matrix_world.copy()
    front = Vector(forward).normalized()
    if not front.length or not 0 <= follow <= 1:
        raise ValueError("Check forward vector and follow strength")
    rest = {k:(world @ b.head, world @ b.tail, (world @ b.matrix).to_quaternion())
            for k,b in bones.items()}
    size = sum((rest[k][0]-rest[k][1]).length for k in ('thigh.L','shin.L'))
    uid = uuid.uuid4().hex
    col = bpy.data.collections.new("Pose Links / " + rig.name)
    bpy.context.scene.collection.children.link(col)
    col[TAG] = rig[TAG] = uid
    update = bpy.context.view_layer.update
    try:
        base = handle(col, 'follow', Matrix.Identity(4), size, 'hidden')
        hips = handle(col, 'hips', Matrix.LocRotScale(rest['hips'][0], world.to_quaternion(), None),
                      .28*size, 'belt')
        hips.parent = base
        link(bones['hips'], 'COPY_LOCATION', hips)
        for side in SIDES:
            for kind, first, second, end, bend in CHAINS:
                a,b,e,p = [k + "." + side for k in (first,second,end,bend)]
                start, joint, finish = rest[a][0], rest[b][0], rest[e][0]
                axis = (finish-start).normalized()
                radius = .106 if kind == 'arm' else .116
                tip = handle(col, e, Matrix.LocRotScale(finish, rest[e][2], None),
                             radius*size, 'ball' if kind == 'arm' else 'box')
                delta = projected(joint-start, axis)
                if delta.length < (finish-start).length*.001:
                    delta = projected(world.to_quaternion() @ front, axis)
                    if kind == 'arm':
                        delta.negate()
                    if delta.length < .01:
                        raise ValueError("Pre-bend limb to define the pole / " + e)
                    # A fully extended chain has no bend plane for Blender's solver.
                    # Seed it with a hidden local rotation, leaving the bone's channels intact.
                    hinge = rest[b][2].inverted() @ delta.cross(axis).normalized()
                    seed = handle(col, 'seed.'+p, Quaternion(hinge, .025).to_matrix().to_4x4(),
                                  size, 'hidden')
                    hint = link(bones[b], 'COPY_ROTATION', seed)
                    hint.owner_space = 'LOCAL'
                    hint.mix_mode = 'AFTER'
                pole = handle(col, p, Matrix.Translation(joint + delta.normalized() * .40*size),
                              .062*size, 'diamond')
                ik = link(bones[b], 'IK', tip)
                ik.chain_count = 2
                ik.use_stretch = False
                ik.pole_target = pole
                # Calibrate pole angle against the initial roll with a measured second sample.
                update()
                def error():
                    now = (world @ bones[a].matrix).to_quaternion()
                    ref = Vector((1,0,0))
                    return signed(projected(now @ ref,axis), projected(rest[a][2] @ ref,axis), axis)
                e0 = error()
                ik.pole_angle = .10
                update()
                sign = 1 if sin(e0-error()) >= 0 else -1
                angle = 0.0
                err = e0
                for _ in range(5):
                    angle = (angle+sign*err+pi)%(2*pi)-pi
                    ik.pole_angle = angle
                    update()
                    err = error()
                    if abs(err) < .0001:
                        break
                link(bones[e], 'COPY_ROTATION', tip)
                if kind == 'arm':
                    pull = link(base, 'CHILD_OF', tip)
                    for ch in ('rotation','scale'):
                        for ax in 'xyz':
                            setattr(pull,'use_'+ch+'_'+ax,False)
                    pull.inverse_matrix = Matrix.Translation(-finish)
                    pull.influence = follow
                update()
        for key, bone in bones.items():
            pos, _, rot = rest[key]
            diff = (world @ bone.matrix).to_quaternion().rotation_difference(rot).angle
            if (world @ bone.head-pos).length > size*.003 or min(diff,2*pi-diff) > .035:
                raise ValueError("Setup changed " + key + ". Check roll and pre-bend the elbows and knees")
        if fingers:
            attach_fingers(rig, finger_map, palms)
        return controls(rig)
    except Exception:
        remove_links(rig)
        raise


def active_rig(ctx):
    o = ctx.active_object
    if not o:
        return None
    if o.type == 'ARMATURE':
        return o
    if o.get(TAG):
        candidates = [a for a in ctx.scene.objects if a.type == 'ARMATURE' and a.get(TAG) == o[TAG]]
        return candidates[0] if len(candidates) == 1 else None
    return o.find_armature()


def reach_errors(rig):
    if not rig or not rig.get(TAG):
        return []
    out = []
    for bone in rig.pose.bones:
        for c in bone.constraints:
            if c.type == 'IK' and c.name.startswith(PREFIX) and c.target:
                error = (rig.matrix_world @ bone.tail - c.target.matrix_world.translation).length
                if error > .003 * bone.length * rig.matrix_world.to_scale().x:
                    out.append(c.target.get(ROLE, c.target.name))
    return out


def smooth_location(obj):
    """Filter one copy of this handle's path. Keep endpoint values and frame times."""
    if not obj.get(ROLE, '').startswith(('hand.', 'elbow.', 'knee.', 'hips')):
        raise ValueError("Select a hand, hip or diamond handle. Foot contacts are protected")
    ad = obj.animation_data
    if not ad or not ad.action or ad.nla_tracks:
        raise ValueError("Needs a keyed handle without NLA strips")
    old = ad.action
    if hasattr(old, 'slots'):
        if len(old.slots) != 1 or len(old.layers) != 1 or len(old.layers[0].strips) != 1:
            raise ValueError("Use a single-slot, single-layer action")
        def curves(act):
            return act.layers[0].strips[0].channelbag(act.slots[0]).fcurves
    else:
        def curves(act):
            return act.fcurves
    def allowed(fc):
        return fc.data_path == 'location' and not fc.lock and not fc.modifiers and len(fc.keyframe_points) >= 3
    if not any(allowed(fc) for fc in curves(old)):
        raise ValueError("Key at least three positions on this handle")
    act = old.copy()
    act.name = old.name + " smooth"
    for fc in curves(act):
        if not allowed(fc):
            continue
        coords = [pt.co.copy() for pt in fc.keyframe_points]
        for i in range(1,len(coords)-1):
            a, b, d = coords[i-1:i+2]
            expected = a.y + (d.y-a.y)*(b.x-a.x)/(d.x-a.x)
            shift = (expected-b.y)*.5
            pt = fc.keyframe_points[i]
            pt.co.y += shift
            pt.handle_left.y += shift
            pt.handle_right.y += shift
        fc.update()
    old.use_fake_user = True
    ad.action = act
    if hasattr(act, 'slots'):
        ad.action_slot = act.slots[0]
    bpy.context.view_layer.update()


# Face channels are independent of body links. Pilot uses object properties.
# Other characters keep their own relative shape keys and animation.
FACE_GROUPS = {
    'Gaze': ['Look X','Look Y','Converge','Aim X.L','Aim X.R','Aim Y.L','Aim Y.R',
             'Pupil.L','Pupil.R'],
    'Lids': ['Blink','Blink.L','Blink.R','Upper Lid.L','Upper Lid.R','Lower Lid.L',
             'Lower Lid.R','Squint.L','Squint.R'],
    'Brows': [a+'.'+s for a in ('Inner Brow','Brow Arch','Outer Brow','Knit') for s in SIDES],
    'Cheeks': [a+'.'+s for a in ('Cheek','Blush') for s in SIDES],
    'Mouth': ['Jaw Open','Jaw Shift','Seal','Pucker','Smile.L','Smile.R','Stretch.L','Stretch.R',
              'Upper Lip.L','Upper Lip.R','Lower Lip.L','Lower Lip.R','Lip Press','Cupid Bow'],
}
FACE_SIGNED = {'Look X','Look Y','Aim X','Aim Y','Pupil','Upper Lid','Lower Lid','Inner Brow',
               'Brow Arch','Outer Brow','Jaw Shift','Smile','Stretch','Upper Lip','Lower Lip','Cupid Bow'}
FACE_FIELDS = [k for fields in FACE_GROUPS.values() for k in fields]
FACE_TAKES = {
    'Neutral': {},
    'Soft smile': {'Smile.L':.48,'Smile.R':.35,'Cheek.L':.33,'Cheek.R':.24,'Blush.L':.25,'Blush.R':.18,'Squint.L':.16,'Squint.R':.09},
    'Delighted': {'Smile.L':.91,'Smile.R':.85,'Jaw Open':.42,'Cheek.L':.8,'Cheek.R':.72,'Blush.L':.7,'Blush.R':.62,'Squint.L':.68,'Squint.R':.61,'Outer Brow.L':.3,'Outer Brow.R':.33},
    'Curious': {'Inner Brow.L':.5,'Brow Arch.L':.7,'Outer Brow.L':.64,'Outer Brow.R':-.21,'Squint.R':.26,'Smile.L':.2,'Jaw Open':.09},
    'Concern': {'Inner Brow.L':.76,'Inner Brow.R':.69,'Outer Brow.L':-.37,'Outer Brow.R':-.42,'Knit.L':.3,'Knit.R':.35,'Smile.L':-.53,'Smile.R':-.44,'Upper Lid.R':-.25},
    'Surprise': {'Inner Brow.L':.7,'Inner Brow.R':.76,'Brow Arch.L':.57,'Brow Arch.R':.62,'Outer Brow.L':.5,'Outer Brow.R':.48,'Upper Lid.L':.85,'Upper Lid.R':.85,'Jaw Open':.67,'Pucker':.76},
    'Focus': {'Inner Brow.L':-.59,'Inner Brow.R':-.69,'Knit.L':.78,'Knit.R':.8,'Squint.L':.35,'Squint.R':.43,'Lip Press':.56,'Smile.L':-.22,'Smile.R':-.19},
    'Doubt': {'Inner Brow.R':.7,'Outer Brow.R':.6,'Brow Arch.R':.37,'Inner Brow.L':-.42,'Squint.L':.42,'Smile.L':-.16,'Smile.R':.14,'Jaw Shift':.28},
    'Sleepy': {'Upper Lid.L':-.92,'Upper Lid.R':-.86,'Lower Lid.L':.25,'Lower Lid.R':.31,'Outer Brow.L':-.44,'Outer Brow.R':-.46,'Jaw Open':.12},
}


def make_visor_controls(obj):
    if any(k in obj for k in FACE_FIELDS):
        raise ValueError("Existing face properties detected")
    obj['pl_visor'] = True
    for name in FACE_FIELDS:
        slider(obj,name,-1.0 if name.split('.')[0] in FACE_SIGNED else 0.0,1.0,
               'Character side. Positive aim is left or up. Zero is neutral.')
        obj.id_properties_ui(name).update(precision=3,step=0.1)


def face_channels(obj):
    """Return display label -> (group, RNA owner, path, preset field, polarity)."""
    if obj is None:
        return {}
    if obj.get('pl_visor'):
        return {k:(group,obj,'["'+k+'"]',k,1) for group,keys in FACE_GROUPS.items() for k in keys if k in obj}
    data = getattr(obj.data,'shape_keys',None)
    if not data or not data.use_relative or data.library or obj.data.library or obj.library:
        return {}
    ad = data.animation_data
    driven = {fc.data_path for fc in ad.drivers} if ad else set()
    mapping = {
        'jawOpen':('Mouth','Jaw Open'), 'jawLeft':('Mouth','Jaw Shift'),
        'jawRight':('Mouth','Jaw Shift',-1),'mouthClose':('Mouth','Seal'),
        'mouthPucker':('Mouth','Pucker'), 'mouthFunnel':('Mouth','Funnel'),
        'browInnerUp':('Brows','Inner Brow.L'), 'cheekPuff':('Cheeks','Puff'),
        'tongueOut':('Mouth','Tongue Out'),'jawForward':('Mouth','Jaw Forward'),
        'mouthRollLower':('Mouth','Lower Roll'),'mouthRollUpper':('Mouth','Upper Roll'),
        'mouthShrugUpper':('Mouth','Upper Shrug'),'mouthShrugLower':('Mouth','Lower Shrug'),
        'mouthLeft':('Mouth','Mouth Left'),'mouthRight':('Mouth','Mouth Right')
    }
    paired = {
        'eyeBlink':('Lids','Blink'),'blink':('Lids','Blink'),'eyeWide':('Lids','Upper Lid'),
        'eyeSquint':('Lids','Squint'),'browOuterUp':('Brows','Outer Brow'),
        'browDown':('Brows','Inner Brow',-1),'browInnerUp':('Brows','Inner Brow'),
        'cheekSquint':('Cheeks','Cheek'),'noseSneer':('Cheeks','Nose Sneer'),
        'mouthSmile':('Mouth','Smile'),'mouthFrown':('Mouth','Smile',-1),
        'mouthStretch':('Mouth','Stretch'),'mouthDimple':('Mouth','Dimple'),
        'mouthPress':('Mouth','Lip Press'),'mouthUpperUp':('Mouth','Upper Lip'),
        'mouthLowerDown':('Mouth','Lower Lip'),
        **{'eyeLook'+k:('Gaze','Look '+k) for k in ('Up','Down','Out','In')}
    }
    for base,(group,key,*sign) in paired.items():
        for side,long in zip(SIDES,('Left','Right')):
            for suffix in (side,long):
                mapping[base+suffix] = (group,key+('.'+side if key!='Lip Press' else ''),*sign)
    lookup = {norm(n):entry for n,entry in mapping.items()}
    result = {}
    for block in list(data.key_blocks)[1:]:
        desc = lookup.get(norm(block.name))
        if not desc or block.mute or block.path_from_id('value') in driven:
            continue
        group,key,*sign = desc
        result[block.name] = (group,block,'value',key,sign[0] if sign else 1)
    return result


def expression(obj,name,amount=1.0,region=None):
    """Set one expression, leaving gaze and eye closure independent."""
    channels = face_channels(obj)
    if not channels or name not in FACE_TAKES:
        raise ValueError("Choose a face with supported channels")
    for group,owner,path,k,sign in channels.values():
        if region and group!=region:
            continue
        if not region and name!='Neutral' and (group=='Gaze' or k.startswith('Blink')):
            continue
        value = FACE_TAKES[name].get(k,0.)*amount*sign
        if path=='value':
            owner.value = max(owner.slider_min,min(owner.slider_max,max(0.,value)))
        else:
            owner[k] = float(value)
    obj.update_tag()
    bpy.context.view_layer.update()


def key_face(obj,region=None):
    for group,owner,path,_,_ in face_channels(obj).values():
        if not region or group==region:
            owner.keyframe_insert(data_path=path,group="Face / "+group)


def blink_keys(obj,side,strength=1.0,timing=None):
    """Key a fast close, a short hold and a softer reopening on the chosen channels."""
    sc = bpy.context.scene
    channels = face_channels(obj)
    keys = ['Blink'] if side=='Both' and 'Blink' in channels else ['Blink.'+s for s in (SIDES if side=='Both' else [side])]
    selected = [c for c in channels.values() if c[3] in keys]
    if not selected:
        raise ValueError("No matching blink control")
    step = (sc.render.fps/sc.render.fps_base)/24
    f = sc.frame_current
    close,pause,release = timing or (max(1,round(2*step)),max(1,round(step)),max(2,round(4*step)))
    hold = close+pause
    end = hold+release
    for group,owner,path,k,_ in selected:
        base = owner.value if path=='value' else owner[k]
        peak = base+(1-base)*strength
        for offset,value in ((0,base),(close,peak),(hold,peak),(end,base)):
            if path=='value':
                owner.value = value
            else:
                owner[k] = value
            owner.keyframe_insert(data_path=path,frame=f+offset,group="Face / Lids")
    sc.frame_set(f)
    return f+end


class PL_OT_face(bpy.types.Operator):
    bl_idname = 'pose_links.face'
    bl_label = 'Face pose'
    bl_options = {'UNDO'}
    mode: bpy.props.StringProperty()
    key: bpy.props.StringProperty()

    def execute(self,ctx):
        obj = ctx.active_object
        try:
            if not face_channels(obj):
                raise ValueError('Select a supported face mesh')
            if self.mode=='POSE':
                expression(obj,self.key,ctx.window_manager.pl_strength)
            elif self.mode=='RESET':
                expression(obj,'Neutral',region=self.key)
            elif self.mode=='BLINK':
                wm = ctx.window_manager
                end = blink_keys(obj,self.key,wm.pl_lid_amount,wm.pl_timing if wm.pl_custom_time else None)
                self.report({'INFO'},'Lids keyed through frame '+str(end))
            elif self.mode=='KEY':
                key_face(obj,self.key)
                self.report({'INFO'},'Keyed '+(self.key or 'face')+' at '+str(ctx.scene.frame_current))
        except (ValueError,RuntimeError) as err:
            self.report({'ERROR'},str(err))
            return {'CANCELLED'}
        return {'FINISHED'}


class PL_PT_face(bpy.types.Panel):
    bl_label = "Face"
    bl_idname = "PL_PT_face"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Pose Links'
    bl_order = 0

    @classmethod
    def poll(cls,ctx):
        return ctx.mode=='OBJECT' and bool(face_channels(ctx.active_object))

    def draw(self,ctx):
        channels = face_channels(ctx.active_object)
        layout = self.layout
        wm = ctx.window_manager
        def button(row,mode,label,key=""):
            op = row.operator('pose_links.face',text=label)
            op.mode,op.key = mode,key
        layout.prop(wm,'pl_strength',text='Preset strength',slider=True)
        grid = layout.grid_flow(columns=3,align=True)
        for name in FACE_TAKES:
            button(grid,'POSE',name,name)
        layout.prop(wm,'pl_area',text='Detail')
        region = wm.pl_area
        box = layout.box()
        present = False
        for label,(group,owner,path,_,_) in channels.items():
            if group==region:
                box.prop(owner,path,text=label,slider=True)
                present = True
        if not present:
            box.label(text="No matching channels")
        else:
            row = box.row(align=True)
            button(row,'RESET','Reset '+region,region)
            button(row,'KEY','Key '+region,region)
        if any(c[3].startswith('Blink') for c in channels.values()):
            layout.label(text='Insert blink keys from current frame')
            layout.prop(wm,'pl_lid_amount',text='Closure',slider=True)
            layout.prop(wm,'pl_custom_time',text='Custom timing in frames')
            if wm.pl_custom_time:
                row = layout.row(align=True)
                for i,text in enumerate(('Close','Hold','Open')):
                    row.prop(wm,'pl_timing',index=i,text=text)
            row = layout.row(align=True)
            for s in ('L','Both','R'):
                button(row,'BLINK',s,s)
        button(layout,'KEY','Key Face Only')



class PL_OT_action(bpy.types.Operator):
    bl_idname = "pose_links.action"
    bl_label = "Body and Hands"
    bl_order = 1
    bl_options = {'REGISTER', 'UNDO'}
    mode: bpy.props.StringProperty(options={'HIDDEN'})
    key: bpy.props.StringProperty(options={'HIDDEN'})

    def invoke(self, ctx, event):
        if self.mode == "REMOVE":
            return ctx.window_manager.invoke_confirm(self, event, title="Remove controls and their animation?", confirm_text="Remove Links")
        return self.execute(ctx)

    def execute(self, ctx):
        rig = active_rig(ctx)
        if not rig or ctx.mode != 'OBJECT':
            self.report({'ERROR'}, "Select your character or handle in Object Mode")
            return {'CANCELLED'}
        try:
            handles = controls(rig)
            if self.mode == 'FACESELECT':
                faces = [o for o in ctx.scene.objects if o.get('pl_visor') and o.parent==rig]
                if len(faces)!=1:
                    raise ValueError('Select the intended face mesh')
                bpy.ops.object.select_all(action='DESELECT')
                faces[0].select_set(True)
                ctx.view_layer.objects.active = faces[0]
            elif self.mode == 'CHECK':
                preflight(rig)
                self.report({'INFO'}, "All 13 bones mapped. Connect to verify pole alignment")
            elif self.mode in {'ADD','SELECT'}:
                if self.mode == 'ADD':
                    handles = build(rig)
                obj = handles[self.key or 'hips']
                bpy.ops.object.select_all(action='DESELECT')
                obj.select_set(True)
                ctx.view_layer.objects.active = obj
                if self.mode == 'ADD':
                    self.report({'INFO'}, "Connected. Press G to move hips or select a handle")
            elif self.mode == 'REMOVE':
                remove_links(rig)
                rig.select_set(True)
                ctx.view_layer.objects.active = rig
            elif self.mode == 'FINGERS':
                count = attach_fingers(rig)
                if not count:
                    raise ValueError("No compatible new chains found. Check finger names, palm layout and constraints")
                self.report({'INFO'}, f"Connected {count} digits. Select a hand")
            elif self.mode in {'GESTURE','KEYHAND'}:
                wrist = ctx.active_object
                if wrist not in handles.values() or not finger_props(wrist):
                    raise ValueError("Select a hand with finger controls")
                if self.mode == 'GESTURE':
                    hand_pose(wrist, self.key)
                else:
                    key_fingers(wrist)
                    self.report({'INFO'}, "Keyed fingers on frame " + str(ctx.scene.frame_current))
            elif self.mode == 'KEY':
                for role, obj in handles.items():
                    if role == 'follow' or role.startswith(('seed.', 'digit.')):
                        continue
                    if role.startswith('hand.'):
                        key_fingers(obj)
                    obj.keyframe_insert(data_path="location", group="Pose Links")
                    if not all(obj.lock_rotation):
                        obj.keyframe_insert(data_path="rotation_euler", group="Pose Links")
                for face in ctx.scene.objects:
                    if face.get('pl_visor') and face.parent==rig:
                        key_face(face)
                self.report({'INFO'}, "Pose keyed on frame " + str(ctx.scene.frame_current))
            elif self.mode == 'SMOOTH':
                smooth_location(ctx.active_object)
                self.report({'INFO'}, "Smoothed a copy. Refresh the path to view changes")
            elif self.mode in {'PATH','CLEAR'}:
                selected = ctx.selected_objects
                if not selected or any(o not in handles.values() for o in selected):
                    raise ValueError("Select only handles for this character")
                if self.mode == 'PATH':
                    bpy.ops.object.paths_calculate(display_type='RANGE', range='SCENE')
                else:
                    bpy.ops.object.paths_clear(only_selected=True)
            else:
                raise ValueError("Unknown operation")
        except (RuntimeError, ValueError, KeyError) as ex:
            self.report({'ERROR'}, str(ex))
            return {'CANCELLED'}
        return {'FINISHED'}


class PL_PT_panel(bpy.types.Panel):
    bl_label = "Body and Hands"
    bl_order = 1
    bl_idname = "PL_PT_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Pose Links'

    def draw(self, ctx):
        layout = self.layout
        rig = active_rig(ctx)
        if face_channels(ctx.active_object):
            layout.label(text="Select a wrist or body handle for IK")
            return
        def button(row, mode, label, key=""):
            op = row.operator('pose_links.action', text=label)
            op.mode, op.key = mode, key
        if ctx.mode != 'OBJECT' or not rig:
            layout.label(text="Object Mode", icon='ARMATURE_DATA')
            layout.label(text="Select a rig, bound mesh or handle.")
            return
        if any(obj.get('pl_visor') and obj.parent==rig for obj in ctx.scene.objects):
            button(layout,"FACESELECT","Select Face")
        layout.label(text=rig.name, icon='ARMATURE_DATA')
        if not rig.get(TAG):
            layout.label(text="Simple humanoid armatures")
            layout.label(text="Start on a saved copy.")
            button(layout,'CHECK','Check Connections')
            button(layout,'ADD','Connect Pose Handles')
            return
        h = controls(rig)
        if len([k for k in h if not k.startswith(('seed.', 'digit.'))]) != 10:
            layout.label(text="Handle missing. Restore your copy.", icon='ERROR')
            button(layout,'REMOVE','Remove Links')
            return
        layout.label(text="G to move   /   R to turn hands or feet")
        button(layout,'SELECT','Hips','hips')
        for part in ('hand','elbow','foot','knee'):
            row = layout.row(align=True)
            for s in SIDES:
                button(row,'SELECT',part.title() + ' ' + s,part+'.'+s)
        wrist = ctx.active_object
        if wrist.get(ROLE,'').startswith('hand.') and finger_props(wrist):
            box = layout.box()
            box.label(text="Fingers / "+wrist[ROLE][-1])
            grid = box.grid_flow(columns=3, align=True)
            for pose in POSES:
                button(grid,'GESTURE',pose,pose)
            for digit in DIGITS:
                key = digit.title()+' Curl'
                if key in wrist:
                    box.prop(wrist, '["'+key+'"]', text=digit.title(), slider=True)
            box.prop(ctx.window_manager,'pl_detail',text="Fine tune")
            title = ctx.window_manager.pl_detail.title()
            for suffix,label in [('Spread','Oppose' if title=='Thumb' else 'Spread'),
                                 ('1','Base'),('2','Middle'),('3','Tip')]:
                key = title+' '+suffix
                if key in wrist:
                    box.prop(wrist, '["'+key+'"]', text=label, slider=True)
            if title+' Curl' not in wrist:
                box.label(text="No matching chain",icon='INFO')
            button(box,'KEYHAND','Key Fingers Only')
        elif any(finger_props(h['hand.'+s]) for s in SIDES):
            layout.label(text="Select a linked hand for fingers")
        if any(not finger_props(h['hand.'+s]) for s in SIDES):
            button(layout,'FINGERS','Connect Missing Finger Chains')
        box = layout.box()
        box.label(text="Hand pull on hips")
        for c in h['follow'].constraints:
            if c.name.startswith(PREFIX) and c.target:
                box.prop(c, 'influence', text=c.target[ROLE], slider=True)
        for role in reach_errors(rig):
            layout.label(text=role + " beyond reach", icon='ERROR')
        layout.label(text="Feet stay planted within reach.")
        layout.separator()
        button(layout,'KEY','Key Entire Pose')
        row = layout.row(align=True)
        button(row,'PATH','Show Path')
        button(row,'CLEAR','Clear Path')
        button(layout,'SMOOTH','Smooth Active Path on Copy')
        layout.separator()
        button(layout,'REMOVE','Remove Links')


# Dialogue controls are optional and independent of the body rig.
def speech_module():
    import runpy
    from pathlib import Path
    root=Path(__file__).absolute().parent
    for p in (root/'speech_sync.py',root.parent.parent/'scripts'/'speech_sync.py'):
        if p.is_file():
            return runpy.run_path(str(p))
    raise RuntimeError("Use the full Pose Links add-on ZIP or portable skill folder")

def pilot_weights(w):
    g=lambda key:w.get(key,0.)
    out={'Jaw Open':min(1.,g('jawOpen')*1.14),'Seal':g('mouthClose'),
         'Lip Press':.54*g('mouthRollLower'),'Pucker':min(1.,g('mouthPucker')+.36*g('mouthFunnel'))}
    for side,sign in [('Left',1),('Right',-1)]:
        suffix='.'+side[0]
        out['Stretch'+suffix]=g('mouthStretch'+side)
        out['Upper Lip'+suffix]=g('mouthUpperUp'+side)
        out['Lower Lip'+suffix]=g('mouthLowerDown'+side)-.48*g('mouthRollLower')
        if 'eyeBlink'+side in w:
            cheek=g('cheekSquint'+side)
            for name,val in {
                'Blink':g('eyeBlink'+side),'Squint':g('eyeSquint'+side),
                'Inner Brow':g('browInnerUp')-g('browDown'+side),
                'Brow Arch':.38*g('browOuterUp'+side),
                'Outer Brow':g('browOuterUp'+side),'Knit':g('browDown'+side),
                'Cheek':cheek,'Blush':cheek*.85,
                'Smile':g('mouthSmile'+side)-g('mouthFrown'+side),
                'Aim X':sign*(g('eyeLookOut'+side)-g('eyeLookIn'+side)),
                'Aim Y':g('eyeLookUp'+side)-g('eyeLookDown'+side)
            }.items():
                out[name+suffix]=val
    return out


def _speech_targets(obj,track):
    if obj.get('pl_visor'):
        if track.get('profile')!='face':
            raise ValueError("Pilot uses the face profile")
        names=pilot_weights(dict.fromkeys(track['channels'],0.))
        return obj, {n:(obj,'["'+n+'"]') for n in names}
    data=getattr(obj.data,'shape_keys',None)
    if not data or data.library or obj.library or obj.data.library or not data.use_relative:
        raise ValueError("Select Pilot's visor or a local mesh with relative face shape keys")
    if obj.data.users>1:
        raise ValueError("Make a single-user mesh copy before animating")
    driven={c.data_path for c in data.animation_data.drivers} if data.animation_data else set()
    mapping={}
    for k in track['channels']:
        names=[norm(k)]
        for side in ('Left','Right'):
            if k.endswith(side): names.append(norm(k[:-len(side)]+side[0]))
        matches=[b for b in list(data.key_blocks)[1:] if norm(b.name) in names and not b.mute and b.path_from_id('value') not in driven]
        if len(matches)==1:
            mapping[k]=(matches[0],'value')
    if not any(k.startswith(('jawOpen','viseme_')) and k!='viseme_sil' for k in mapping):
        raise ValueError("No matching editable jawOpen or speech viseme shape keys")
    return data,mapping


def bake_speech(obj,track,audio,start=None):
    """Bake a new editable action and pack the matching voice at the same origin."""
    import math
    import os
    sc=bpy.context.scene
    if not os.path.isfile(audio):
        raise ValueError("Matching audio missing")
    if track.get('schema')!='pose-links/1' or not 1<=track['fps']<=240 or not 0<track['duration']<=3600:
        raise ValueError("Expected a Pose Links dialogue take")
    rows=track['frames']
    channels=track['channels']
    if (len(rows)!=math.ceil(track['duration']*track['fps'])+1 or
        any(len(row['values'])!=len(channels) or not all(0<=v<=1 for v in row['values']) for row in rows)):
        raise ValueError("Incomplete performance data")
    owner,targets=_speech_targets(obj,track)
    fps=sc.render.fps/sc.render.fps_base
    first=sc.frame_current if start is None else int(start)
    last=first+math.ceil(track['duration']*fps)-1
    anim=owner.animation_data_create()
    if anim.nla_tracks or getattr(anim,'use_tweak_mode',False):
        raise ValueError("Use a working copy without active NLA layers on the face")
    old=anim.action
    if old and hasattr(old,'slots') and (len(old.slots)!=1 or len(old.layers)!=1 or len(old.layers[0].strips)!=1):
        raise ValueError("Use a single-slot face action on a separate take")
    edits=sc.sequence_editor_create()
    strips=edits.strips if hasattr(edits,'strips') else edits.sequences
    busy={s.channel for s in strips if s.frame_final_start<=last and s.frame_final_end>first}
    ch=next((i for i in range(1,129) if i not in busy),None)
    if ch is None: raise ValueError("No free sequencer channel")
    sound=None
    previous=[(o,p,o.value if p=='value' else o[n]) for n,(o,p) in targets.items()]
    try:
        if old:
            copy=old.copy()
            anim.action=copy
            if hasattr(copy,'slots'):
                anim.action_slot=copy.slots[0]
                curves=copy.layers[0].strips[0].channelbag(copy.slots[0]).fcurves
            else:
                curves=copy.fcurves
            replace={o.path_from_id('value') if p=='value' else p for o,p in targets.values()}
            for fc in list(curves):
                if fc.data_path in replace: curves.remove(fc)
        sound=strips.new_sound("Pose Links / Dialogue",str(audio),ch,first)
        sound.sound.pack()
        for frame in range(first,last+1):
            t=(frame-first)/fps*track['fps']
            a=min(len(rows)-1,int(t))
            b=min(len(rows)-1,a+1)
            frac=t-a
            w={n:x+(y-x)*frac for n,x,y in zip(channels,rows[a]['values'],rows[b]['values'])}
            if obj.get('pl_visor'): w=pilot_weights(w)
            for n,(o,p) in targets.items():
                if p=='value':
                    o.value=max(o.slider_min,min(o.slider_max,w[n]))
                else:o[n]=w[n]
                if not o.keyframe_insert(data_path=p,frame=frame,group='Dialogue'):
                    raise RuntimeError('Could not key '+n)
        anim.action.name='Pose Links / Dialogue'
        act=anim.action
        curves=act.layers[0].strips[0].channelbag(anim.action_slot).fcurves if hasattr(act,'slots') else act.fcurves
        paths={o.path_from_id('value') if p=='value' else p for o,p in targets.values()}
        for fc in curves:
            if fc.data_path in paths:
                for pt in fc.keyframe_points: pt.interpolation='LINEAR'
                fc.update()
        if old: old.use_fake_user=True
    except Exception:
        if sound: strips.remove(sound)
        anim.action=old
        for o,p,v in previous:
            if p=='value':o.value=v
            else:o[p[2:-2]]=v
        raise
    sc.frame_end=max(last,sc.frame_end)
    sc.frame_set(first)
    return first,last,len(targets)


class PL_OT_speech(bpy.types.Operator):
    bl_idname="pose_links.speech"
    bl_label="Sync Dialogue"
    bl_options={'UNDO'}
    filepath: bpy.props.StringProperty(subtype='FILE_PATH')
    filter_glob: bpy.props.StringProperty(default='*.wav;*.mp3;*.m4a;*.ogg;*.flac;*.json',options={'HIDDEN'})
    style: bpy.props.EnumProperty(name="Expression",items=[(k,k.title(),'') for k in ('warm','neutral','curious','serious','concerned','bright')])
    amount: bpy.props.FloatProperty(name="Acting",default=.65,min=0,max=1)
    english: bpy.props.BoolProperty(name="English dialogue",default=True)
    visemes: bpy.props.BoolProperty(name="Use viseme_PP style keys",default=False)
    recognizer: bpy.props.StringProperty(name='Optional Rhubarb path',subtype='FILE_PATH')
    transcript: bpy.props.StringProperty(name='Optional English text file',subtype='FILE_PATH')
    def invoke(self,ctx,event):
        ctx.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}
    def execute(self,ctx):
        import json, tempfile
        from pathlib import Path
        try:
            src=Path(bpy.path.abspath(self.filepath))
            with tempfile.TemporaryDirectory() as d:
                if src.suffix.lower()=='.json':
                    take=json.loads(src.read_text(encoding='utf-8-sig'))
                    folder=src.parent
                else:
                    folder=Path(d)/'take'
                    take=speech_module()['generate'](src,folder,style=self.style,acting=self.amount,
                         rhubarb=bpy.path.abspath(self.recognizer) if self.recognizer else None,
                         language='en' if self.english else 'phonetic',profile='visemes' if self.visemes else 'face',
                         transcript=bpy.path.abspath(self.transcript) if self.transcript else None)
                a,b,n=bake_speech(ctx.active_object,take,folder/'voice.wav')
            self.report({'INFO'},f"Keyed {n} controls at frames {a} to {b}. Voice packed.")
            return {'FINISHED'}
        except Exception as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}


class PL_PT_speech(bpy.types.Panel):
    bl_label='Dialogue'
    bl_idname='PL_PT_speech'
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='Pose Links'
    bl_order=0
    @classmethod
    def poll(cls,ctx):
        o=ctx.active_object
        return ctx.mode=='OBJECT' and o and (o.get('pl_visor') or bool(getattr(o.data,'shape_keys',None)))
    def draw(self,ctx):
        self.layout.label(text="Start at frame "+str(ctx.scene.frame_current))
        self.layout.operator('pose_links.speech',text="Sync Audio or Take JSON")



CLASSES = (PL_OT_speech, PL_PT_speech, PL_OT_face, PL_PT_face, PL_OT_action, PL_PT_panel)


def register():
    bpy.types.WindowManager.pl_lid_amount = bpy.props.FloatProperty(name="Closure",min=0,max=1,default=1.0,precision=3)
    bpy.types.WindowManager.pl_custom_time = bpy.props.BoolProperty(name="Override timing",default=False)
    bpy.types.WindowManager.pl_timing = bpy.props.IntVectorProperty(name="Frames",size=3,min=1,max=120,default=(2,1,4))
    bpy.types.WindowManager.pl_area = bpy.props.EnumProperty(
        name="Face region", items=[(k,k,"Adjust "+k) for k in FACE_GROUPS],default="Gaze")
    bpy.types.WindowManager.pl_strength = bpy.props.FloatProperty(
        name="Strength",default=.55,min=0,max=1,precision=3,description="Amount used next time you choose a preset")
    bpy.types.WindowManager.pl_detail = bpy.props.EnumProperty(
        name="Digit", items=[(d,d.title(),"Adjust each joint") for d in DIGITS], default='index')
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    del bpy.types.WindowManager.pl_strength
    del bpy.types.WindowManager.pl_lid_amount
    del bpy.types.WindowManager.pl_custom_time
    del bpy.types.WindowManager.pl_timing
    del bpy.types.WindowManager.pl_area
    del bpy.types.WindowManager.pl_detail
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()

