"""Kubo Keepers: hero, enemy and hut models.
Run:  python3 make_models.py OUTDIR
Builds every model from smooth primitives, exports one .glb per model plus one
combined .blend. Units are meters, origin at the base centre, models face -Y in
Blender (= +Z in three.js). Wings that the game flaps are separate objects named
wingL / wingR; a carried shield is named shield.
"""
import bpy, bmesh, math, os, sys

OUT = sys.argv[-1] if len(sys.argv) > 1 and not sys.argv[-1].endswith('.py') else 'out'
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)

MATS = {}
def mat(hexcol, rough=0.6, metal=0.0, glow=None):
    key = (hexcol, rough, metal, glow)
    if key in MATS: return MATS[key]
    m = bpy.data.materials.new(f"m_{hexcol.strip('#')}{'_g' if glow else ''}")
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    c = tuple(int(hexcol[i:i+2], 16) / 255 for i in (1, 3, 5))
    lin = tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)
    b.inputs['Base Color'].default_value = (*lin, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if glow:
        g = tuple(int(glow[i:i+2], 16) / 255 for i in (1, 3, 5))
        b.inputs['Emission Color'].default_value = (*g, 1)
        b.inputs['Emission Strength'].default_value = 1.0
    MATS[key] = m
    return m

PARTS = []
def _done(o, m, smooth=True, angle=None):
    o.data.materials.append(m)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.context.view_layer.objects.active = o
    if angle is not None: bpy.ops.object.shade_smooth_by_angle(angle=angle)
    elif smooth: bpy.ops.object.shade_smooth()
    PARTS.append(o)
    return o

def sph(loc, s, m, seg=14, ring=9, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=0.5, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = s if isinstance(s, (tuple, list)) else (s, s, s)
    return _done(o, m)

def cyl(loc, r, d, m, v=14, rot=(0, 0, 0), r2=None, bevel=0.0):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r2, depth=d, location=loc, rotation=rot)
    o = bpy.context.object
    if bevel:
        mod = o.modifiers.new('b', 'BEVEL'); mod.width = bevel; mod.segments = 2
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='b')
    return _done(o, m, angle=0.7)

def cone(loc, r, d, m, v=12, rot=(0, 0, 0), r2=0.0):
    return cyl(loc, r, d, m, v, rot, r2=r2)

def box(loc, s, m, bevel=0.03, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.scale = s
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        mod = o.modifiers.new('b', 'BEVEL'); mod.width = bevel; mod.segments = 3
        bpy.ops.object.modifier_apply(modifier='b')
    return _done(o, m, angle=0.6)

def tor(loc, R, r, m, rot=(0, 0, 0), maj=18, mn=6):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=maj, minor_segments=mn, location=loc, rotation=rot)
    return _done(bpy.context.object, m)

def limb(a, b, r, m, v=8):
    """Rounded capsule from point a to point b."""
    ax, ay, az = a; bx, by, bz = b
    dx, dy, dz = bx - ax, by - ay, bz - az
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    mid = ((ax + bx) / 2, (ay + by) / 2, (az + bz) / 2)
    o = cyl(mid, r, L, m, v)
    o.rotation_mode = 'QUATERNION'
    from mathutils import Vector
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector((dx, dy, dz)).normalized())
    sph(a, r * 2, m, 8, 5); sph(b, r * 2, m, 8, 5)
    return o

def tri(pts, m):
    me = bpy.data.meshes.new('tri'); me.from_pydata(pts, [], [(0, 1, 2)]); me.update()
    o = bpy.data.objects.new('tri', me); bpy.context.scene.collection.objects.link(o)
    return _done(o, m, smooth=False)

def wing(name, loc, s, m, side):
    o = sph(loc, s, m, 12, 6)
    o.name = name
    PARTS.remove(o)
    return o

WHITE, INK = mat('#FFFFFF', 0.3), mat('#1B1F3B', 0.35)
def eyes(z, y, sep, size, look=0.0):
    for sx in (-1, 1):
        sph((sx * sep, y, z), size, WHITE, 12, 8)
        sph((sx * sep + look, y - size * 0.38, z), size * 0.55, INK, 10, 6)
        sph((sx * sep - size * 0.12, y - size * 0.58, z + size * 0.15), size * 0.16, WHITE, 6, 4)

def brows(z, y, sep, w, ang):
    for sx in (-1, 1):
        box((sx * sep, y, z), (w, 0.03, 0.035), INK, 0.01, rot=(0, sx * ang, 0))

def export(name, extra=()):
    """Join all PARTS into 'body', keep extra named objects separate, export."""
    bpy.ops.object.select_all(action='DESELECT')
    for o in PARTS: o.select_set(True)
    bpy.context.view_layer.objects.active = PARTS[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.join()
    body = bpy.context.object; body.name = 'body'
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    body.parent = root
    for e in extra:
        bpy.ops.object.select_all(action='DESELECT'); e.select_set(True)
        bpy.context.view_layer.objects.active = e
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        e.parent = root
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in [body, *extra])
    bpy.ops.object.select_all(action='DESELECT')
    for o in [root, body, *extra]: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + '.glb'), export_format='GLB',
                              use_selection=True, export_apply=True, export_yup=True)
    body.name = name + '_body'
    for e in extra: e.name = name + '_' + e.name
    # keep it for the .blend, moved aside on a grid
    n = len(REPORT); root.location = ((n % 8) * 3.0, (n // 8) * 3.0, 0)
    REPORT.append((name, tris))
    PARTS.clear()

REPORT = []

# ---------------------------------------------------------------- palette
P = {k: mat(v) for k, v in dict(
    mud='#8B5A3C', mudD='#6B4128', liz='#5FAF4A', lizD='#3E8A35', stone='#7E848F', stoneD='#5A606B',
    moth='#8C5BD6', mothW='#D9C3FF', gnat='#E8C547', ogre='#4F7A3A', ogreB='#79A860', ivory='#E8E2C8',
    moss='#5FA34A', wood='#8B5A2B', woodD='#5C3A1A', straw='#E3C27A', strawD='#C9A45E',
    orange='#F28C28', blue='#4A90D9', leaf='#3E9B3A', red='#D62839', skin='#C98F62', skinL='#E7B98F',
    hair='#1B1B1B', polo='#8FC3EA', pink='#F49AC1', slacks='#2C2F3A', paper='#F6F4EE', paperD='#E9E5D8',
    cardboard='#C99A62', strapB='#2E86DE', black='#22252E', grey='#9AA0AD', vest='#FF7A1A', hat='#E9D9A8',
    roach='#6B3E1F', roachD='#4A2A14', duster='#F49AC1', curler='#8FD3FF', bill='#F28C28', clip='#9B6B3A',
    wall='#F7E3A1', trim='#9DD3C8', gi='#9AA3AE', glass='#7FD3F7', guard='#3D4A6B').items()}
GOLD = mat('#F5C518', 0.3, 0.6, glow='#6A5000')
GEM = mat('#46D1C8', 0.2, 0.1, glow='#0F5F5A')
GLOWG = mat('#9CFF8A', 0.4, 0, glow='#3FAF30')
YEL = mat('#FFE14D', 0.4, 0, glow='#8A6A00')
NEONG = mat('#E9F23A', 0.4, 0, glow='#555500')

# ================================================================ ENEMIES (Gubat)
def mud_imp():
    sph((0, 0, 0.34), (0.66, 0.6, 0.58), P['mud'])
    for sx in (-1, 1):
        cone((sx * 0.17, 0.02, 0.62), 0.06, 0.16, P['mudD'], rot=(0, sx * 0.4, 0))
        sph((sx * 0.13, -0.02, 0.06), (0.16, 0.2, 0.12), P['mudD'])
        sph((sx * 0.3, -0.05, 0.28), (0.12, 0.12, 0.16), P['mud'])
    for x, z in ((0.2, 0.18), (-0.15, 0.12), (0.05, 0.08)): sph((x, -0.24, z), (0.08, 0.06, 0.12), P['mudD'])
    eyes(0.44, -0.24, 0.12, 0.13); brows(0.54, -0.27, 0.12, 0.1, 0.35)
    sph((0, -0.29, 0.3), (0.12, 0.04, 0.05), INK)
    export('orig_grunt')

def dart_lizard():
    sph((0, 0.02, 0.24), (0.32, 0.62, 0.28), P['liz'])
    sph((0, -0.36, 0.32), (0.26, 0.3, 0.22), P['liz'])
    for i in range(5):
        t = i / 4; sph((0, 0.32 + t * 0.5, 0.22 - t * 0.12), 0.16 - t * 0.11, P['lizD'], 12, 8)
    for i in range(4): cone((0, -0.15 + i * 0.13, 0.38 - i * 0.015), 0.04, 0.12, P['lizD'], 8)
    for sx in (-1, 1):
        for y in (-0.18, 0.2): limb((sx * 0.12, y, 0.18), (sx * 0.24, y - 0.04, 0.03), 0.035, P['lizD'])
    eyes(0.38, -0.46, 0.08, 0.1)
    export('orig_runner')

def stone_beetle():
    sph((0, 0.06, 0.36), (0.98, 1.08, 0.62), P['stone'])
    box((0, 0.06, 0.66), (0.03, 1.0, 0.04), P['stoneD'], 0.01)
    for x, y in ((0.25, 0.2), (-0.2, 0.35), (0.1, -0.15)): sph((x, y, 0.62), (0.22, 0.2, 0.06), P['moss'])
    sph((0, -0.48, 0.28), (0.42, 0.32, 0.3), P['stoneD'])
    for sx in (-1, 1):
        cone((sx * 0.1, -0.68, 0.2), 0.04, 0.2, P['ivory'], rot=(math.radians(-80), 0, sx * 0.4))
        for y in (-0.2, 0.05, 0.3): limb((sx * 0.36, y, 0.22), (sx * 0.52, y - 0.05, 0.02), 0.04, P['stoneD'])
    eyes(0.36, -0.62, 0.11, 0.11)
    export('orig_tank')

def night_moth():
    sph((0, 0, 0), (0.3, 0.46, 0.28), P['moth'])
    sph((0, -0.24, 0.04), (0.22, 0.2, 0.2), P['moth'])
    for sx in (-1, 1):
        limb((sx * 0.05, -0.3, 0.12), (sx * 0.16, -0.46, 0.3), 0.012, INK)
        sph((sx * 0.16, -0.46, 0.3), 0.05, P['mothW'], 8, 6)
    eyes(0.08, -0.33, 0.07, 0.08)
    wl = wing('wingL', (-0.3, 0, 0.06), (0.52, 0.42, 0.04), P['mothW'], -1)
    wr = wing('wingR', (0.3, 0, 0.06), (0.52, 0.42, 0.04), P['mothW'], 1)
    export('orig_flyer', (wl, wr))

def gnatling():
    sph((0, 0, 0.18), 0.32, P['gnat'])
    for sx in (-1, 1): sph((sx * 0.12, 0.04, 0.34), (0.16, 0.1, 0.03), P['mothW'], 10, 6)
    eyes(0.22, -0.13, 0.07, 0.08)
    export('orig_swarm')

def bog_ogre():
    sph((0, 0, 0.78), (1.36, 1.2, 1.3), P['ogre'])
    sph((0, -0.34, 0.6), (0.9, 0.5, 0.8), P['ogreB'])
    for sx in (-1, 1):
        cone((sx * 0.35, 0, 1.45), 0.11, 0.42, P['ivory'], rot=(0, sx * 0.35, 0))
        cone((sx * 0.18, -0.6, 0.58), 0.05, 0.18, P['ivory'], rot=(0, 0, 0))
        limb((sx * 0.6, -0.05, 0.95), (sx * 0.85, -0.25, 0.4), 0.13, P['ogre'])
        sph((sx * 0.85, -0.25, 0.32), 0.3, P['ogre'])
        sph((sx * 0.32, 0, 0.12), (0.34, 0.4, 0.26), P['ogre'])
    eyes(1.0, -0.56, 0.2, 0.22); brows(1.15, -0.6, 0.2, 0.2, 0.4)
    box((0, -0.6, 0.72), (0.4, 0.05, 0.06), INK, 0.02)
    export('orig_boss')

def golden_beetle():
    sph((0, 0.04, 0.32), (0.64, 0.78, 0.5), GOLD)
    box((0, 0.04, 0.56), (0.025, 0.72, 0.03), P['woodD'], 0.01)
    sph((0, -0.34, 0.26), (0.34, 0.26, 0.24), P['woodD'])
    for sx in (-1, 1):
        for y in (-0.12, 0.12, 0.3): limb((sx * 0.26, y, 0.18), (sx * 0.38, y - 0.04, 0.02), 0.03, P['woodD'])
    cyl((0, 0.02, 0.62), 0.12, 0.1, GEM, 6, r2=0.04)
    eyes(0.32, -0.46, 0.09, 0.09)
    export('orig_treasure')

def moss_mender():  # healer
    cyl((0, 0, 0.25), 0.16, 0.42, P['paperD'], 16, r2=0.13)
    sph((0, 0, 0.55), (0.66, 0.66, 0.36), GLOWG)
    for x, y in ((0.15, -0.18), (-0.18, 0.05), (0.05, 0.2)): sph((x, y, 0.68), 0.1, WHITE, 10, 6)
    limb((0.22, -0.05, 0.3), (0.32, -0.1, 0.05), 0.025, P['woodD'])
    limb((0.32, -0.1, 0.05), (0.32, -0.1, 0.8), 0.02, P['wood'])
    sph((0.32, -0.1, 0.84), 0.12, GLOWG, 10, 8)
    eyes(0.3, -0.15, 0.06, 0.08)
    export('orig_healer')

def shellback():  # shield carrier
    sph((0, 0.05, 0.3), (0.62, 0.7, 0.46), P['liz'])
    sph((0, 0.1, 0.42), (0.66, 0.72, 0.42), P['woodD'])
    sph((0, -0.32, 0.34), (0.26, 0.24, 0.24), P['liz'])
    for sx in (-1, 1): sph((sx * 0.24, -0.05, 0.08), (0.16, 0.2, 0.14), P['lizD'])
    eyes(0.4, -0.43, 0.08, 0.08)
    sh = cyl((0, -0.62, 0.42), 0.36, 0.08, P['wood'], 24, rot=(math.pi / 2, 0, 0), bevel=0.02)
    PARTS.remove(sh); sh.name = 'shield'
    rim = tor((0, -0.665, 0.42), 0.35, 0.03, P['woodD'], rot=(math.pi / 2, 0, 0)); PARTS.remove(rim)
    boss = sph((0, -0.68, 0.42), 0.12, P['grey']); PARTS.remove(boss)
    for o in (rim, boss):
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); sh.select_set(True)
        bpy.context.view_layer.objects.active = sh; bpy.ops.object.join()
    sh = bpy.context.object; sh.name = 'shield'
    export('orig_shield', (sh,))

# ================================================================ ENEMIES (Sahod)
def legs(sep, top, h, m=INK, foot=None):
    for sx in (-1, 1):
        limb((sx * sep, 0, top), (sx * sep, 0, 0.06), 0.04, m)
        sph((sx * sep, -0.04, 0.04), (0.12, 0.18, 0.08), foot or m)

def bayarin():
    box((0, 0, 0.42), (0.66, 0.1, 0.46), P['paper'], 0.04)
    box((0, -0.052, 0.55), (0.66, 0.012, 0.08), P['red'], 0.004)
    tri([(-0.31, -0.058, 0.63), (0, -0.058, 0.4), (0.31, -0.058, 0.63)], P['paperD'])
    eyes(0.34, -0.08, 0.13, 0.11); brows(0.47, -0.1, 0.13, 0.1, -0.4)
    legs(0.12, 0.2, 0.2)
    export('pinoy_grunt')

def rider():
    box((0, 0, 0.2), (0.26, 0.66, 0.14), P['black'], 0.05)
    for y in (-0.28, 0.28): cyl((0, y, 0.12), 0.12, 0.07, INK, 18, rot=(0, math.pi / 2, 0))
    limb((0, -0.3, 0.2), (0, -0.26, 0.5), 0.025, P['grey'])
    box((0, -0.26, 0.52), (0.36, 0.04, 0.04), P['grey'], 0.015)
    sph((0, 0.02, 0.5), (0.26, 0.22, 0.36), P['strapB'])
    sph((0, -0.02, 0.8), 0.24, P['skinL'])
    sph((0, 0.0, 0.86), (0.28, 0.3, 0.22), P['orange'])
    box((0, 0.24, 0.6), (0.36, 0.3, 0.32), P['orange'], 0.04)
    for sx in (-1, 1): limb((sx * 0.1, -0.05, 0.6), (sx * 0.14, -0.24, 0.52), 0.03, P['strapB'])
    eyes(0.8, -0.12, 0.05, 0.05)
    export('pinoy_runner')

def collector():
    cyl((0, 0, 0.5), 0.3, 0.62, P['black'], 20, r2=0.26, bevel=0.03)
    sph((0, 0, 1.0), 0.42, P['skin'])
    sph((0, 0.03, 1.1), (0.4, 0.4, 0.22), P['hair'])
    box((0, -0.19, 1.02), (0.36, 0.04, 0.08), INK, 0.015)
    for sx in (-1, 1):
        limb((sx * 0.3, 0, 0.72), (sx * 0.34, -0.12, 0.42), 0.07, P['black'])
        limb((sx * 0.12, 0, 0.22), (sx * 0.12, 0, 0.04), 0.08, INK)
    box((0.34, -0.2, 0.5), (0.24, 0.03, 0.32), P['clip'], 0.01)
    box((0.34, -0.215, 0.48), (0.2, 0.01, 0.24), P['paper'], 0.003)
    box((0, -0.2, 0.86), (0.14, 0.02, 0.04), INK, 0.008)
    export('pinoy_tank')

def ipis():
    sph((0, 0, 0), (0.32, 0.58, 0.18), P['roach'])
    sph((0, -0.28, 0.02), (0.22, 0.18, 0.15), P['roachD'])
    for sx in (-1, 1):
        limb((sx * 0.05, -0.34, 0.06), (sx * 0.22, -0.62, 0.12), 0.01, P['roachD'])
        for y in (-0.1, 0.05, 0.2): limb((sx * 0.14, y, -0.04), (sx * 0.3, y + 0.05, -0.12), 0.015, P['roachD'])
    eyes(0.06, -0.36, 0.07, 0.07)
    wl = wing('wingL', (-0.2, 0.06, 0.08), (0.42, 0.62, 0.03), mat('#A87A4F', 0.3), -1)
    wr = wing('wingR', (0.2, 0.06, 0.08), (0.42, 0.62, 0.03), mat('#A87A4F', 0.3), 1)
    export('pinoy_flyer', (wl, wr))

def marites():
    cone((0, 0, 0.3), 0.22, 0.52, P['duster'], 18, r2=0.12)
    for i in range(4): sph((math.cos(i * 1.6) * 0.17, math.sin(i * 1.6) * 0.17, 0.25), 0.06, mat('#FFFFFF', 0.5), 8, 6)
    sph((0, 0, 0.66), 0.27, P['skin'])
    sph((0, 0.03, 0.73), (0.28, 0.28, 0.2), P['hair'])
    for x in (-0.09, 0, 0.09): cyl((x, 0.0, 0.83), 0.045, 0.11, P['curler'], 10, rot=(0, math.pi / 2, 0))
    limb((0.12, -0.02, 0.48), (0.17, -0.12, 0.64), 0.03, P['skin'])
    box((0.17, -0.12, 0.69), (0.07, 0.02, 0.13), INK, 0.01)
    eyes(0.67, -0.12, 0.06, 0.06)
    export('pinoy_swarm')

def bill_kuryente():
    box((0, 0, 0.9), (1.5, 0.2, 1.1), P['bill'], 0.08)
    tri([(-0.7, -0.105, 1.41), (0, -0.105, 0.98), (0.7, -0.105, 1.41)], mat('#E07A1A'))
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.2, depth=0.06, location=(0.12, -0.12, 0.78), rotation=(math.pi / 2, 0, 0.3))
    _done(bpy.context.object, YEL, angle=0.5)
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.2, depth=0.06, location=(-0.05, -0.12, 0.55), rotation=(math.pi / 2, 0, math.pi + 0.3))
    _done(bpy.context.object, YEL, angle=0.5)
    eyes(1.05, -0.12, 0.25, 0.2); brows(1.2, -0.16, 0.25, 0.2, -0.45)
    for sx in (-1, 1):
        limb((sx * 0.35, 0, 0.36), (sx * 0.38, 0, 0.08), 0.08, INK)
        sph((sx * 0.4, -0.06, 0.06), (0.22, 0.3, 0.12), INK)
        limb((sx * 0.72, 0, 0.9), (sx * 0.95, -0.1, 0.6), 0.06, INK)
    export('pinoy_boss')

def balikbayan():
    box((0, 0, 0.5), (0.62, 0.55, 0.5), P['cardboard'], 0.04)
    box((0, 0, 0.5), (0.64, 0.57, 0.08), P['strapB'], 0.01)
    box((0, 0, 0.5), (0.08, 0.57, 0.52), P['red'], 0.01)
    eyes(0.58, -0.29, 0.14, 0.11)
    legs(0.14, 0.26, 0.2)
    export('pinoy_treasure')

def fake_post():
    box((0, 0, 0), (0.6, 0.04, 0.72), P['paper'], 0.015)
    box((0, -0.025, 0.25), (0.6, 0.01, 0.15), YEL, 0.004)
    box((0, -0.025, -0.05), (0.48, 0.01, 0.12), P['red'], 0.004)
    for i in range(3): sph((-0.17 + i * 0.17, -0.03, -0.25), (0.1, 0.02, 0.1), P['strapB'], 10, 6)
    eyes(0.12, -0.05, 0.1, 0.09)
    wl = wing('wingL', (-0.4, 0.02, 0.02), (0.34, 0.26, 0.02), P['paperD'], -1)
    wr = wing('wingR', (0.4, 0.02, 0.02), (0.34, 0.26, 0.02), P['paperD'], 1)
    export('pinoy_scam', (wl, wr))

def listahan():
    box((0, 0, 1.0), (1.25, 0.12, 1.6), P['clip'], 0.05)
    box((0, -0.07, 0.95), (1.05, 0.02, 1.35), P['paper'], 0.01)
    for i in range(7): box((-0.05, -0.085, 1.45 - i * 0.17), (0.8, 0.008, 0.035), mat('#5B6075'), 0.003)
    box((0, -0.08, 1.78), (0.5, 0.08, 0.14), P['grey'], 0.03)
    limb((0.72, -0.05, 0.95), (0.85, -0.05, 1.6), 0.05, P['strapB'])
    eyes(1.5, -0.12, 0.2, 0.17); brows(1.66, -0.14, 0.2, 0.22, -0.4)
    for sx in (-1, 1):
        limb((sx * 0.3, 0, 0.3), (sx * 0.3, 0, 0.06), 0.07, INK)
        sph((sx * 0.3, -0.06, 0.05), (0.2, 0.28, 0.1), INK)
    export('pinoy_listahan')

def interes():  # healer: a floating percent sign that makes debts grow back
    sph((0, 0, 0.42), (0.5, 0.36, 0.5), mat('#B36BEA', 0.4, 0, glow='#5A2A8A'))
    tor((-0.13, -0.17, 0.58), 0.065, 0.025, WHITE, rot=(math.pi / 2, 0, 0))
    tor((0.13, -0.17, 0.27), 0.065, 0.025, WHITE, rot=(math.pi / 2, 0, 0))
    box((0, -0.18, 0.42), (0.05, 0.02, 0.5), WHITE, 0.01, rot=(0, 0.7, 0))
    eyes(0.62, -0.15, 0.1, 0.07)
    for sx in (-1, 1): sph((sx * 0.26, 0, 0.42), (0.1, 0.1, 0.18), mat('#B36BEA', 0.4))
    export('pinoy_healer')

def sekyu():  # shield carrier: a security guard with a big round shield
    cyl((0, 0, 0.42), 0.24, 0.5, P['guard'], 20, r2=0.21, bevel=0.03)
    sph((0, 0, 0.84), 0.34, P['skin'])
    cyl((0, 0.01, 0.98), 0.2, 0.1, P['guard'], 18, bevel=0.02)
    box((0, -0.12, 1.0), (0.36, 0.14, 0.03), INK, 0.01)
    cyl((0, -0.08, 1.04), 0.04, 0.03, YEL, 10, rot=(math.pi / 2, 0, 0))
    for sx in (-1, 1): limb((sx * 0.1, 0, 0.2), (sx * 0.1, 0, 0.04), 0.07, INK)
    eyes(0.84, -0.15, 0.08, 0.08)
    sh = cyl((0, -0.4, 0.55), 0.38, 0.06, mat('#5A6B82', 0.4, 0.3), 24, rot=(math.pi / 2, 0, 0), bevel=0.02)
    PARTS.remove(sh)
    st = box((0, -0.44, 0.62), (0.3, 0.01, 0.06), YEL, 0.005); PARTS.remove(st)
    bpy.ops.object.select_all(action='DESELECT'); st.select_set(True); sh.select_set(True)
    bpy.context.view_layer.objects.active = sh; bpy.ops.object.join()
    sh = bpy.context.object; sh.name = 'shield'
    export('pinoy_shield', (sh,))

# ================================================================ HEROES
def guardian(col, hat):
    sph((0, 0, 0.44), (0.62, 0.56, 0.66), col)
    sph((0, -0.16, 0.38), (0.4, 0.3, 0.42), mat('#FFE9C9'))
    for sx in (-1, 1):
        limb((sx * 0.13, 0, 0.16), (sx * 0.14, 0, 0.05), 0.07, P['woodD'])
        sph((sx * 0.14, -0.05, 0.04), (0.16, 0.22, 0.09), P['woodD'])
        limb((sx * 0.27, 0, 0.5), (sx * 0.36, -0.08, 0.32), 0.05, col)
        sph((sx * 0.37, -0.09, 0.3), 0.1, col, 10, 8)
    eyes(0.56, -0.24, 0.11, 0.13)
    sph((0, -0.28, 0.44), (0.1, 0.03, 0.04), INK)
    if hat == 'leaf':
        cone((0, 0, 0.9), 0.46, 0.22, P['leaf'], 24, r2=0.08)
        for a in range(6):
            r = a * math.pi / 3
            sph((math.cos(r) * 0.36, math.sin(r) * 0.36, 0.86), (0.26, 0.12, 0.03), P['leaf'], 12, 6, rot=(0, 0, r))
        limb((0, 0, 1.0), (0.04, 0, 1.12), 0.02, P['leafD'] if 'leafD' in P else P['woodD'])
    else:
        sph((0, 0, 0.88), (0.76, 0.76, 0.4), P['red'])
        for x, y, z in ((0.15, -0.18, 0.98), (-0.2, -0.05, 1.0), (0.02, 0.2, 1.02), (0.24, 0.12, 0.95)):
            sph((x, y, z), (0.12, 0.12, 0.05), WHITE, 10, 6)

def worker(shirt, lady, tupad=False):
    for sx in (-1, 1):
        limb((sx * 0.1, 0, 0.36), (sx * 0.1, 0, 0.06), 0.07, P['slacks'])
        sph((sx * 0.1, -0.04, 0.04), (0.14, 0.22, 0.08), INK)
        limb((sx * 0.25, 0, 0.72), (sx * 0.29, -0.06, 0.42), 0.055, shirt)
        sph((sx * 0.29, -0.07, 0.38), 0.1, P['skin'], 10, 8)
    sph((0, 0, 0.56), (0.48, 0.32, 0.5), shirt)
    cyl((0, 0, 0.82), 0.07, 0.08, P['skin'])
    sph((0, 0, 1.0), (0.38, 0.36, 0.4), P['skin'])
    sph((0, 0.03, 1.08), (0.41, 0.4, 0.3), P['hair'])
    eyes(1.0, -0.17, 0.08, 0.08)
    sph((0, -0.19, 0.92), (0.08, 0.02, 0.03), mat('#8A3A3A'))
    if tupad:
        box((0, 0, 0.58), (0.5, 0.34, 0.4), P['vest'], 0.08)
        box((0, -0.17, 0.62), (0.5, 0.01, 0.045), NEONG, 0.005)
        cyl((0, 0, 1.2), 0.36, 0.03, P['hat'], 28)
        sph((0, 0, 1.24), (0.38, 0.38, 0.2), P['hat'])
        limb((-0.3, -0.12, 0.2), (-0.36, -0.2, 0.95), 0.02, mat('#C9A36A'))
        cone((-0.3, -0.12, 0.12), 0.12, 0.26, mat('#D9B86A'), 12, r2=0.03)
    elif not lady:
        box((0, -0.16, 0.64), (0.05, 0.01, 0.24), P['red'], 0.005)
        box((0, -0.165, 0.5), (0.12, 0.01, 0.09), WHITE, 0.005)
        box((0, 0.2, 0.58), (0.36, 0.16, 0.4), mat('#3D4A5C'), 0.06)
    if lady and not tupad:
        sph((0, 0.22, 1.02), (0.16, 0.22, 0.16), P['hair'])
        tor((0, 0, 1.08), 0.2, 0.018, P['slacks'], rot=(0, math.pi / 2, 0))
        sph((0.21, -0.02, 0.98), 0.07, P['slacks'], 10, 8)
        limb((0.2, -0.04, 0.96), (0.1, -0.2, 0.92), 0.012, P['slacks'])
        cyl((0.29, -0.12, 0.46), 0.06, 0.2, P['strapB'], 14)
    if lady and tupad:
        sph((0, 0.24, 1.0), (0.14, 0.2, 0.14), P['hair'])

def hero(name, fn):
    fn(); export(name)

# ================================================================ HUTS
def hut_orig():
    cyl((0, 0, 0.55), 0.75, 1.1, P['wood'], 28, bevel=0.03)
    for z in (0.3, 0.6, 0.9): tor((0, 0, z), 0.75, 0.025, P['woodD'], maj=28, mn=6)
    for i, (r, z) in enumerate(((1.08, 1.25), (0.85, 1.55), (0.55, 1.82))):
        cone((0, 0, z), r, 0.48, P['straw'] if i % 2 == 0 else P['strawD'], 28, r2=r * 0.55)
    cone((0, 0, 2.08), 0.32, 0.3, P['straw'], 20)
    box((0, -0.74, 0.42), (0.42, 0.06, 0.78), mat('#3A2412'), 0.06)
    limb((-0.42, -0.82, 0.95), (-0.42, -0.82, 0.8), 0.015, INK)
    sph((-0.42, -0.84, 0.75), 0.13, mat('#FFD27A', 0.4, 0, glow='#B07A1A'))
    for a in range(10):
        r = math.radians(110 + a * 14)
        cyl((math.cos(r) * 1.25, math.sin(r) * 1.25, 0.22), 0.035, 0.44, P['woodD'], 8)
    export('orig_hut')

def hut_pinoy():
    box((0, 0, 0.55), (1.6, 1.6, 1.1), P['wall'], 0.04)
    box((0, 0, 0.16), (1.63, 1.63, 0.3), P['trim'], 0.03)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.6, depth=0.7, location=(0, 0, 1.45), rotation=(0, 0, math.pi / 4))
    o = bpy.context.object; _done(o, P['gi'], angle=0.4)
    for i in range(7): box((-0.8 + i * 0.27, -0.8, 1.13), (0.02, 0.05, 0.05), mat('#7E8691'), 0.005)
    box((0, -0.81, 0.45), (0.42, 0.04, 0.76), mat('#7A4E2D'), 0.03)
    sph((0.14, -0.84, 0.45), 0.05, GOLD, 8, 6)
    box((0.55, -0.81, 0.75), (0.36, 0.03, 0.32), P['glass'], 0.02)
    box((0.55, -0.83, 0.75), (0.4, 0.02, 0.03), WHITE, 0.005)
    box((-0.55, -0.81, 0.75), (0.36, 0.03, 0.32), P['glass'], 0.02)
    for x in (-0.9, 0.9):
        cyl((x, -1.05, 0.12), 0.12, 0.24, mat('#B5523B'), 14, r2=0.09)
        sph((x, -1.05, 0.34), (0.26, 0.26, 0.22), P['moss'])
    for i in range(6): box((-0.45 + i * 0.18, -1.3, 0.25), (0.04, 0.04, 0.5), WHITE, 0.01)
    box((0, -1.3, 0.42), (1.0, 0.04, 0.04), WHITE, 0.01)
    export('pinoy_hut')

for f in (mud_imp, dart_lizard, stone_beetle, night_moth, gnatling, bog_ogre, golden_beetle, moss_mender, shellback,
          bayarin, rider, collector, ipis, marites, bill_kuryente, balikbayan, fake_post, listahan, interes, sekyu):
    f()
hero('orig_hero0', lambda: guardian(P['orange'], 'leaf'))
hero('orig_hero1', lambda: guardian(P['blue'], 'mushroom'))
hero('pinoy_hero0', lambda: worker(P['polo'], False))
hero('pinoy_hero1', lambda: worker(P['pink'], True))
hero('pinoy_hero0_tupad', lambda: worker(P['polo'], False, True))
hero('pinoy_hero1_tupad', lambda: worker(P['pink'], True, True))
hut_orig(); hut_pinoy()

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'kubo-keepers-models.blend'))
for n, t in REPORT: print(f'{n:22s} {t:6d} tris  {os.path.getsize(os.path.join(OUT, n + ".glb")) // 1024:4d} KB')
