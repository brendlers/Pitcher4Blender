# SPDX-License-Identifier: GPL-3.0-or-later
"""Live shader mode: colour the surface with a node material (view layer override).

The GPU overlay draws its own copy of the mesh. In Sculpt Mode Blender draws
the surface directly (PBVH) and does not report the geometry changes while
sculpting, so that copy would be stale. In this mode Blender itself colours the
current surface through a material override in Material Preview, so the result
is always live, also with Multires and Dyntopo.

Everything this module changes (material override, viewport shading,
view transform) is remembered and restored when the mode ends and before
the file is saved, so nothing of it ends up in the .blend file.
"""

import math
import traceback

import bpy
from bpy.app.handlers import persistent

MAT_NAME = ".Pitcher Overhang"
_TICK = 0.25

# view layer pointer -> state of what we changed
_managed = {}
_error_reported = False
_last_bed = 0.0


# --------------------------------------------------------------------------
# Node material

def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _sock(sockets, identifier):
    return next(s for s in sockets if s.identifier == identifier)


def _build_material():
    mat = bpy.data.materials.new(MAT_NAME)
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()
    x = [0]

    def node(kind, name=None, **props):
        n = nodes.new(kind)
        if name:
            n.name = n.label = name
        for k, v in props.items():
            setattr(n, k, v)
        n.location = (x[0], 0)
        x[0] += 40
        return n

    def value(name):
        return node("ShaderNodeValue", name).outputs[0]

    def rgb(name):
        return node("ShaderNodeRGB", name).outputs[0]

    def math_(op, a, b=None, c=None, clamp=False):
        n = node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                links.new(v, n.inputs[i])
        return n.outputs[0]

    def mix(fac, a, b):
        n = node("ShaderNodeMix", data_type='RGBA')
        links.new(fac, _sock(n.inputs, "Factor_Float"))
        links.new(a, _sock(n.inputs, "A_Color"))
        links.new(b, _sock(n.inputs, "B_Color"))
        return _sock(n.outputs, "Result_Color")

    # Parameters (Value/RGB nodes -> changing them needs no shader recompile).
    thr = value("thr")
    inv1 = value("inv1")
    inv2 = value("inv2")
    step = value("step")
    step_on = value("step_on")
    mode = value("mode")
    bed_on = value("bed_on")
    bed_z = value("bed_z")
    bed_tol = value("bed_tol")
    shading = value("shading")
    c_crit_lo, c_crit_hi = rgb("crit_lo"), rgb("crit_hi")
    c_ok_lo, c_ok_hi, c_top = rgb("ok_lo"), rgb("ok_hi"), rgb("top")
    c_bed, c_neutral, c_overhang = rgb("bed"), rgb("neutral"), rgb("overhang")

    geo = node("ShaderNodeNewGeometry")
    sep_n = node("ShaderNodeSeparateXYZ")
    links.new(geo.outputs["True Normal"], sep_n.inputs[0])
    nz = sep_n.outputs["Z"]

    # theta = degrees(acos(clamp(-nz, -1, 1)))  (0 = facing down, 180 = facing up)
    negz = math_('MULTIPLY', nz, -1.0)
    negz = math_('MAXIMUM', math_('MINIMUM', negz, 1.0), -1.0)
    theta = math_('DEGREES', math_('ARCCOSINE', negz))

    # Colour steps: theta_q = theta + step_on * ((floor(theta/step)+0.5)*step - theta)
    q = math_('MULTIPLY', math_('ADD', math_('FLOOR', math_('DIVIDE', theta, step)), 0.5), step)
    theta_q = math_('MULTIPLY_ADD', math_('SUBTRACT', q, theta), step_on, theta)

    seg1 = mix(math_('MULTIPLY', theta_q, inv1, clamp=True), c_crit_lo, c_crit_hi)
    seg2 = mix(math_('MULTIPLY', math_('SUBTRACT', theta_q, thr), inv2, clamp=True), c_ok_lo, c_ok_hi)
    seg3 = mix(math_('MULTIPLY', math_('SUBTRACT', theta_q, 90.0), 1.0 / 90.0, clamp=True), c_ok_hi, c_top)

    is_crit = math_('LESS_THAN', theta, thr)
    c23 = mix(math_('LESS_THAN', theta, 90.0001), seg3, seg2)
    gradient = mix(is_crit, c23, seg1)
    slicer = mix(is_crit, c_neutral, c_overhang)
    col = mix(mode, gradient, slicer)

    # Facets facing down that lie on the build plate.
    sep_p = node("ShaderNodeSeparateXYZ")
    links.new(geo.outputs["Position"], sep_p.inputs[0])
    on_z = math_('LESS_THAN', math_('SUBTRACT', sep_p.outputs["Z"], bed_z), bed_tol)
    down = math_('LESS_THAN', nz, -1e-4)
    col = mix(math_('MULTIPLY', math_('MULTIPLY', on_z, down), bed_on), col, c_bed)

    # MatCap-like head light: shade = 1 + shading * ((0.35 + 0.65*|N·I|) - 1)
    dot = node("ShaderNodeVectorMath", operation='DOT_PRODUCT')
    links.new(geo.outputs["True Normal"], dot.inputs[0])
    links.new(geo.outputs["Incoming"], dot.inputs[1])
    facing = math_('ABSOLUTE', _sock(dot.outputs, "Value"))
    lit = math_('MULTIPLY_ADD', facing, 0.65, 0.35)
    shade = math_('MULTIPLY_ADD', math_('SUBTRACT', lit, 1.0), shading, 1.0)

    emit = node("ShaderNodeEmission")
    links.new(col, emit.inputs["Color"])
    links.new(shade, emit.inputs["Strength"])
    out = node("ShaderNodeOutputMaterial")
    links.new(emit.outputs[0], out.inputs["Surface"])
    return mat


def get_material(create=True):
    mat = bpy.data.materials.get(MAT_NAME)
    if mat is None and create:
        mat = _build_material()
    return mat


def sync(scene, bed_z=None):
    """Copy the settings of ``scene`` into the material's parameter nodes."""
    global _last_bed
    mat = get_material(create=False)
    if mat is None or mat.node_tree is None:
        return
    s = scene.pitcher
    nodes = mat.node_tree.nodes
    thr = math.degrees(s.threshold)
    step = math.degrees(s.step)

    def setv(name, v):
        sock = nodes[name].outputs[0]
        if abs(sock.default_value - v) > 1e-9:
            sock.default_value = v

    def setc(name, c):
        lin = tuple(srgb_to_linear(v) for v in c) + (1.0,)
        sock = nodes[name].outputs[0]
        if any(abs(a - b) > 1e-6 for a, b in zip(sock.default_value, lin)):
            sock.default_value = lin

    setv("thr", thr)
    setv("inv1", 1.0 / max(thr, 1e-3))
    setv("inv2", 1.0 / max(90.0 - thr, 1e-3))
    setv("step", step)
    setv("step_on", 1.0 if step > 0.0 else 0.0)
    setv("mode", 1.0 if s.mode == 'SLICER' else 0.0)
    setv("bed_on", 1.0 if s.bed_highlight else 0.0)
    setv("bed_tol", s.bed_tolerance + 1e-6)
    setv("shading", s.shading)
    if bed_z is not None:
        _last_bed = bed_z
    setv("bed_z", 0.0 if s.bed_mode == 'WORLD' else _last_bed)
    for name, prop in (("crit_lo", "color_crit_lo"), ("crit_hi", "color_crit_hi"),
                       ("ok_lo", "color_ok_lo"), ("ok_hi", "color_ok_hi"), ("top", "color_top"),
                       ("bed", "color_bed"), ("neutral", "color_neutral"),
                       ("overhang", "color_overhang")):
        setc(name, getattr(s, prop))


# --------------------------------------------------------------------------
# Activation state

def is_live(view_layer):
    """True when the live shader currently colours this view layer."""
    mat = bpy.data.materials.get(MAT_NAME)
    return mat is not None and view_layer is not None and view_layer.material_override == mat


def _wanted(win):
    s = getattr(win.scene, "pitcher", None)
    if s is None or not s.enabled:
        return False
    if s.method == 'SHADER':
        return True
    ob = win.view_layer.objects.active
    return ob is not None and ob.mode == 'SCULPT'


def _scene_bed(win):
    from .ui import scene_lowest_z
    with bpy.context.temp_override(window=win):
        return scene_lowest_z(bpy.context)


def _activate(win):
    scene, vl = win.scene, win.view_layer
    mat = get_material()
    sync(scene, bed_z=_scene_bed(win))
    st = {
        "view_layer": vl,
        "scene": scene,
        "prev_override": vl.material_override,
        "prev_cm": None,
        "spaces": [],   # (space, previous shading type)
    }
    vl.material_override = mat
    if scene.pitcher.exact_colors:
        vs = scene.view_settings
        st["prev_cm"] = (vs.view_transform, vs.look)
        vs.view_transform = 'Standard'
    return st


def _apply_spaces(win, st):
    known = [sp for sp, _ in st["spaces"]]
    for area in win.screen.areas:
        if area.type != 'VIEW_3D':
            continue
        space = area.spaces.active
        if any(space == k for k in known):
            continue
        prev = space.shading.type
        if prev in {'SOLID', 'WIREFRAME'}:
            space.shading.type = 'MATERIAL'
        st["spaces"].append((space, prev))


def _deactivate(st):
    mat = bpy.data.materials.get(MAT_NAME)
    try:
        vl = st["view_layer"]
        if mat is not None and vl.material_override == mat:
            vl.material_override = st["prev_override"]
    except (ReferenceError, AttributeError):
        pass
    try:
        if st["prev_cm"] is not None:
            vs = st["scene"].view_settings
            if vs.view_transform == 'Standard':
                vs.view_transform, vs.look = st["prev_cm"]
    except (ReferenceError, AttributeError, TypeError):
        pass
    for space, prev in st["spaces"]:
        try:
            if prev in {'SOLID', 'WIREFRAME'} and space.shading.type == 'MATERIAL':
                space.shading.type = prev
        except (ReferenceError, AttributeError):
            pass


def deactivate_all():
    for st in list(_managed.values()):
        _deactivate(st)
    _managed.clear()


def _tick():
    global _error_reported
    try:
        wm = bpy.context.window_manager
        wanted_keys = set()
        for win in wm.windows:
            vl = win.view_layer
            key = vl.as_pointer()
            if not _wanted(win):
                continue
            wanted_keys.add(key)
            st = _managed.get(key)
            if st is None:
                st = _managed[key] = _activate(win)
            elif vl.material_override != get_material():
                vl.material_override = get_material()  # e.g. undone
            _apply_spaces(win, st)
        for key in [k for k in _managed if k not in wanted_keys]:
            _deactivate(_managed.pop(key))
    except Exception:
        if not _error_reported:
            _error_reported = True
            print("Pitcher: error in the live shader")
            traceback.print_exc()
    return _TICK


@persistent
def _on_save_pre(*_args):
    deactivate_all()  # never save the temporary override / shading / view transform


@persistent
def _on_load_post(*_args):
    _managed.clear()


def register():
    bpy.app.handlers.save_pre.append(_on_save_pre)
    bpy.app.handlers.load_post.append(_on_load_post)
    bpy.app.timers.register(_tick, first_interval=_TICK, persistent=True)


def unregister():
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
    deactivate_all()
    for lst, fn in ((bpy.app.handlers.save_pre, _on_save_pre),
                    (bpy.app.handlers.load_post, _on_load_post)):
        if fn in lst:
            lst.remove(fn)
    mat = bpy.data.materials.get(MAT_NAME)
    if mat is not None and mat.users == 0:
        bpy.data.materials.remove(mat)
