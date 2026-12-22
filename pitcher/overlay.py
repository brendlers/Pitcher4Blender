# SPDX-License-Identifier: GPL-3.0-or-later
"""Viewport drawing: per-object GPU batches, draw handlers and the legend."""

import math
import traceback

import blf
import bpy
import gpu
import numpy as np
from bpy.app.handlers import persistent
from bpy.app.translations import pgettext_iface as iface_
from gpu_extras.batch import batch_for_shader

from . import material
from .translations import CTX
from . import shader as sh

_DRAWABLE_TYPES = {'MESH', 'CURVE', 'SURFACE', 'META', 'FONT'}

_handle_3d = None
_handle_2d = None
_cache = {}          # key -> _Entry
_draw_counter = 0
_error_reported = False


class _Entry:
    __slots__ = ("batch", "verts", "uid", "data_uid", "seen", "bed_key", "bed_z")

    def __init__(self, batch, verts, uid, data_uid):
        self.batch = batch
        self.verts = verts
        self.uid = uid
        self.data_uid = data_uid
        self.seen = 0
        self.bed_key = None
        self.bed_z = 0.0

    def lowest_z(self, matrix):
        """World-space Z of the lowest vertex for this placement (cached)."""
        key = tuple(matrix[2])
        if key != self.bed_key:
            row = np.array(matrix[2], dtype=np.float64)
            self.bed_z = float((self.verts @ row[:3]).min() + row[3]) if len(self.verts) else 0.0
            self.bed_key = key
        return self.bed_z


def clear_cache():
    _cache.clear()


def clear_bed_cache():
    for e in _cache.values():
        e.bed_key = None


def _build_entry(ob_eval, shader, uid, data_uid):
    """Triangulate the evaluated object into a batch with flat facet normals.

    Slicers work on the triangles of the exported mesh, so every triangle is
    coloured by its own facet normal (no smooth shading).
    """
    try:
        mesh = ob_eval.to_mesh()
    except RuntimeError:
        return _Entry(None, np.empty((0, 3), np.float32), uid, data_uid)
    try:
        if mesh is None:
            return _Entry(None, np.empty((0, 3), np.float32), uid, data_uid)
        mesh.calc_loop_triangles()
        n_tri = len(mesh.loop_triangles)
        n_vert = len(mesh.vertices)
        co = np.empty(n_vert * 3, np.float32)
        mesh.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        if n_tri == 0:
            return _Entry(None, co, uid, data_uid)
        tri = np.empty(n_tri * 3, np.int32)
        mesh.loop_triangles.foreach_get("vertices", tri)
        tri_nor = np.empty(n_tri * 3, np.float32)
        mesh.loop_triangles.foreach_get("normal", tri_nor)
        pos = np.ascontiguousarray(co[tri])
        nor = np.ascontiguousarray(np.repeat(tri_nor.reshape(-1, 3), 3, axis=0))
        batch = batch_for_shader(shader, 'TRIS', {"pos": pos, "nor": nor})
        return _Entry(batch, co, uid, data_uid)
    finally:
        ob_eval.to_mesh_clear()


def _pack_params(s, rv3d):
    vp = rv3d.perspective_matrix
    floats = [vp[r][c] for c in range(4) for r in range(4)]  # column major

    view_inv = rv3d.view_matrix.inverted()
    is_persp = rv3d.window_matrix[3][3] < 0.5
    if is_persp:
        cam = view_inv.translation
        floats += [cam.x, cam.y, cam.z, 1.0]
    else:
        d = view_inv.col[2].xyz.normalized()
        floats += [d.x, d.y, d.z, 0.0]

    floats += [
        math.degrees(s.threshold),
        0.0 if s.mode == 'GRADIENT' else 1.0,
        math.degrees(s.step),
        s.opacity,
    ]
    floats += [s.bed_tolerance, 1.0 if s.bed_highlight else 0.0, s.shading, s.depth_offset]
    # The 3D overlay buffer is scene-linear (converted to sRGB for display),
    # the colour properties are display (sRGB) values.
    for col in (s.color_crit_lo, s.color_crit_hi, s.color_ok_lo, s.color_ok_hi,
                s.color_top, s.color_bed, s.color_neutral, s.color_overhang):
        floats += [material.srgb_to_linear(col[0]), material.srgb_to_linear(col[1]),
                   material.srgb_to_linear(col[2]), 1.0]
    return floats


def _iter_drawables(context, depsgraph, s):
    view_layer = context.view_layer
    space = context.space_data
    for inst in depsgraph.object_instances:
        ob = inst.object
        if ob.type not in _DRAWABLE_TYPES:
            continue
        owner = inst.parent if inst.is_instance else ob
        owner_orig = owner.original
        try:
            if not owner_orig.visible_get(view_layer=view_layer, viewport=space):
                continue
            if s.only_selected and not owner_orig.select_get(view_layer=view_layer):
                continue
        except (RuntimeError, ReferenceError):
            continue
        # Sculpt Mode draws the live surface itself; a copy of it would be stale.
        if owner_orig.mode == 'SCULPT':
            continue
        orig = ob.original
        uid = orig.session_uid
        # Geometry-Nodes instances share the original object: tell them apart by data.
        if inst.is_instance and orig == owner_orig and ob.data is not None:
            key = (uid, ob.data.as_pointer())
        else:
            key = (uid, 0)
        data_uid = orig.data.session_uid if orig.data is not None else None
        yield ob, key, uid, data_uid, inst.matrix_world.copy()


def _draw_3d():
    global _error_reported, _draw_counter
    context = bpy.context
    scene = context.scene
    s = getattr(scene, "pitcher", None)
    if s is None or not s.enabled:
        return
    rv3d = context.region_data
    if rv3d is None or context.space_data is None:
        return
    if (context.space_data.shading.type in {'MATERIAL', 'RENDERED'}
            and material.is_live(context.view_layer)):
        return  # the live shader colours the surface already
    try:
        shader = sh.get_shader()
        ubo = sh.update_params(_pack_params(s, rv3d))
        depsgraph = context.evaluated_depsgraph_get()
        _draw_counter += 1

        gpu.state.depth_test_set('LESS_EQUAL')
        gpu.state.depth_mask_set(True)
        if s.opacity < 1.0:
            gpu.state.blend_set('ALPHA')

        shader.bind()
        shader.uniform_block("params", ubo)

        items = []
        for ob, key, uid, data_uid, matrix in _iter_drawables(context, depsgraph, s):
            entry = _cache.get(key)
            if entry is None:
                entry = _build_entry(ob, shader, uid, data_uid)
                _cache[key] = entry
            entry.seen = _draw_counter
            if entry.batch is not None:
                items.append((entry, matrix))

        scene_bed = 0.0
        if s.bed_mode == 'SCENE' and items:
            scene_bed = min(e.lowest_z(m) for e, m in items)

        for entry, matrix in items:
            if s.bed_mode == 'WORLD':
                bed_z = 0.0
            elif s.bed_mode == 'SCENE':
                bed_z = scene_bed
            else:
                bed_z = entry.lowest_z(matrix)
            normal_matrix = matrix.to_3x3().inverted_safe().transposed().to_4x4()
            normal_matrix[0][3] = bed_z  # packed into the unused column, see shader
            shader.uniform_float("ModelMatrix", matrix)
            shader.uniform_float("NormalMatrix", normal_matrix)
            entry.batch.draw(shader)

        # Forget objects that have not been drawn for a while.
        if _draw_counter % 200 == 0:
            for k in [k for k, e in _cache.items() if _draw_counter - e.seen > 400]:
                del _cache[k]
    except Exception:
        if not _error_reported:
            _error_reported = True
            print("Pitcher: error while drawing the overhang view")
            traceback.print_exc()
    finally:
        gpu.state.blend_set('NONE')
        gpu.state.depth_mask_set(False)
        gpu.state.depth_test_set('NONE')


# --------------------------------------------------------------------------
# Legend

def _draw_2d():
    context = bpy.context
    s = getattr(context.scene, "pitcher", None)
    if s is None or not (s.enabled and s.show_legend):
        return
    region = context.region
    area = context.area
    if region is None or area is None:
        return

    ui = context.preferences.system.ui_scale
    # Keep clear of regions drawn on top of the viewport (toolbar, asset shelf).
    x_off = y_off = 0
    for r in area.regions:
        if r.width <= 1 or r.height <= 1:
            continue
        if r.type == 'TOOLS':
            x_off = max(x_off, r.x + r.width - region.x)
        elif r.type in {'ASSET_SHELF', 'ASSET_SHELF_HEADER'}:
            y_off = max(y_off, r.y + r.height - region.y)
    x0 = x_off + 20 * ui
    y0 = y_off + 28 * ui
    width = min(360 * ui, region.width - x0 - 60 * ui)
    height = 12 * ui
    if width < 120 * ui:
        return

    thr = math.degrees(s.threshold)
    step = math.degrees(s.step)

    # Colour bar: 1° segments, coloured exactly like the shader.
    pos, col = [], []
    for i in range(180):
        theta = i + 0.5
        theta_q = (math.floor(theta / step) + 0.5) * step if step > 0 else theta
        r, g, b = sh.ramp_color(s, theta, theta_q)
        xa = x0 + width * i / 180.0
        xb = x0 + width * (i + 1) / 180.0
        quad = [(xa, y0), (xb, y0), (xb, y0 + height),
                (xa, y0), (xb, y0 + height), (xa, y0 + height)]
        pos += quad
        col += [(r, g, b, 1.0)] * 6

    gpu.state.blend_set('ALPHA')
    smooth = gpu.shader.from_builtin('SMOOTH_COLOR')
    batch_for_shader(smooth, 'TRIS', {"pos": pos, "color": col}).draw(smooth)

    # Tick marks.
    ticks = sorted({0.0, thr, 90.0, 180.0 - thr, 180.0})
    uniform = gpu.shader.from_builtin('UNIFORM_COLOR')
    lines = []
    for t in ticks:
        x = x0 + width * t / 180.0
        lines += [(x, y0 - 3 * ui), (x, y0)]
    uniform.uniform_float("color", (1.0, 1.0, 1.0, 0.9))
    batch_for_shader(uniform, 'LINES', {"pos": lines}).draw(uniform)
    gpu.state.blend_set('NONE')

    font = 0
    blf.enable(font, blf.SHADOW)
    blf.shadow(font, 3, 0.0, 0.0, 0.0, 0.8)
    blf.color(font, 1.0, 1.0, 1.0, 0.95)

    blf.size(font, 11 * ui)
    for t in ticks:
        label = f"{min(t, 180.0 - t):.0f}°"
        w, _h = blf.dimensions(font, label)
        blf.position(font, x0 + width * t / 180.0 - w / 2, y0 - 15 * ui, 0)
        blf.draw(font, label)

    blf.size(font, 12 * ui)
    if s.mode == 'SLICER':
        title = iface_("Overhangs below {:.0f}° to the horizontal need support", CTX).format(thr)
    else:
        title = iface_("Slope to the horizontal  ·  threshold angle {:.0f}°", CTX).format(thr)
    blf.position(font, x0, y0 + height + 8 * ui, 0)
    blf.draw(font, title)

    blf.size(font, 10 * ui)
    blf.position(font, x0, y0 + height + 24 * ui, 0)
    blf.color(font, 0.85, 0.85, 0.85, 0.9)
    blf.draw(font, iface_("facing down (ceiling)  →  wall  →  facing up (top side)", CTX))
    blf.disable(font, blf.SHADOW)


# --------------------------------------------------------------------------
# Cache invalidation

@persistent
def _on_depsgraph_update(_scene, depsgraph):
    if not _cache:
        return
    uids, data_uids = set(), set()
    for upd in depsgraph.updates:
        if not upd.is_updated_geometry:
            continue
        idb = upd.id
        try:
            uid = idb.original.session_uid
        except (AttributeError, ReferenceError):
            continue
        if isinstance(idb, bpy.types.Object):
            uids.add(uid)
        else:
            data_uids.add(uid)
    if uids or data_uids:
        for k in [k for k, e in _cache.items() if e.uid in uids or e.data_uid in data_uids]:
            del _cache[k]


@persistent
def _on_load(*_args):
    clear_cache()


def register():
    global _handle_3d, _handle_2d
    _handle_3d = bpy.types.SpaceView3D.draw_handler_add(_draw_3d, (), 'WINDOW', 'POST_VIEW')
    _handle_2d = bpy.types.SpaceView3D.draw_handler_add(_draw_2d, (), 'WINDOW', 'POST_PIXEL')
    bpy.app.handlers.depsgraph_update_post.append(_on_depsgraph_update)
    bpy.app.handlers.frame_change_post.append(_on_depsgraph_update)
    bpy.app.handlers.load_post.append(_on_load)


def unregister():
    global _handle_3d, _handle_2d
    for lst, fn in ((bpy.app.handlers.depsgraph_update_post, _on_depsgraph_update),
                    (bpy.app.handlers.frame_change_post, _on_depsgraph_update),
                    (bpy.app.handlers.load_post, _on_load)):
        if fn in lst:
            lst.remove(fn)
    if _handle_3d is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_handle_3d, 'WINDOW')
        _handle_3d = None
    if _handle_2d is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_handle_2d, 'WINDOW')
        _handle_2d = None
    clear_cache()
    sh.free()
