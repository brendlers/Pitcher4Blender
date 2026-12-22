# SPDX-License-Identifier: GPL-3.0-or-later
import math

import bmesh
import bpy
from bpy.app.translations import pgettext_iface as iface_, pgettext_rpt as rpt_

from .translations import CTX


def facet_theta(world_normal):
    """Angle between a facet normal and straight down, in degrees (0 = ceiling)."""
    n = world_normal.normalized()
    return math.degrees(math.acos(max(-1.0, min(1.0, -n.z))))


def describe_theta(theta, threshold_deg):
    if theta < 90.0:
        state = iface_("needs support", CTX) if theta < threshold_deg else iface_("printable", CTX)
        return iface_("{:.1f}° facing down – {}", CTX).format(theta, state)
    if theta == 90.0:
        return iface_("90° – vertical wall", CTX)
    return iface_("{:.1f}° facing up – uncritical", CTX).format(180.0 - theta)


def scene_lowest_z(context):
    """Lowest world Z of all visible drawable objects (evaluated geometry)."""
    import numpy as np
    depsgraph = context.evaluated_depsgraph_get()
    lowest = None
    for ob in context.visible_objects:
        if ob.type not in {'MESH', 'CURVE', 'SURFACE', 'META', 'FONT'}:
            continue
        ob_eval = ob.evaluated_get(depsgraph)
        try:
            me = ob_eval.to_mesh()
        except RuntimeError:
            continue
        try:
            if me is None or not len(me.vertices):
                continue
            co = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", co)
            row = np.array(ob_eval.matrix_world[2], dtype=np.float64)
            z = float((co.reshape(-1, 3) @ row[:3]).min() + row[3])
            lowest = z if lowest is None else min(lowest, z)
        finally:
            ob_eval.to_mesh_clear()
    return 0.0 if lowest is None else lowest


class PITCHER_OT_select_overhangs(bpy.types.Operator):
    """Select all faces whose overhang is flatter than the threshold angle"""
    bl_idname = "pitcher.select_overhangs"
    bl_label = "Select Overhangs"
    bl_translation_context = CTX
    bl_options = {'REGISTER', 'UNDO'}

    extend: bpy.props.BoolProperty(name="Extend", default=False, translation_context=CTX)
    ignore_bed: bpy.props.BoolProperty(
        name="Ignore Bed", default=True, translation_context=CTX,
        description="Do not select faces that rest on the print bed",
    )

    @classmethod
    def poll(cls, context):
        return context.mode == 'EDIT_MESH'

    def execute(self, context):
        s = context.scene.pitcher
        thr = math.degrees(s.threshold)
        context.tool_settings.mesh_select_mode = (False, False, True)
        total = 0
        scene_bed = scene_lowest_z(context) if s.bed_mode == 'SCENE' else 0.0
        for ob in context.objects_in_mode_unique_data:
            if ob.type != 'MESH':
                continue
            me = ob.data
            bm = bmesh.from_edit_mesh(me)
            mw = ob.matrix_world
            nm = mw.to_3x3().inverted_safe().transposed()
            if s.bed_mode == 'WORLD':
                bed_z = 0.0
            elif s.bed_mode == 'SCENE':
                bed_z = scene_bed
            else:
                bed_z = min(((mw @ v.co).z for v in bm.verts), default=0.0)
            tol = s.bed_tolerance
            if not self.extend:
                for f in bm.faces:
                    f.select_set(False)
            for f in bm.faces:
                if f.hide:
                    continue
                if facet_theta(nm @ f.normal) >= thr:
                    continue
                if self.ignore_bed and s.bed_highlight and all(
                        (mw @ v.co).z <= bed_z + tol for v in f.verts):
                    continue
                f.select_set(True)
                total += 1
            bm.select_flush_mode()
            bmesh.update_edit_mesh(me, loop_triangles=False, destructive=False)
        self.report({'INFO'}, rpt_("{} overhang faces below {:.0f}° selected", CTX).format(total, thr))
        return {'FINISHED'}


class PITCHER_OT_preset(bpy.types.Operator):
    """Set the threshold angle"""
    bl_idname = "pitcher.set_threshold"
    bl_label = "Set Threshold Angle"
    bl_translation_context = CTX
    bl_options = {'REGISTER', 'UNDO'}

    angle: bpy.props.FloatProperty(name="Angle", subtype='ANGLE', translation_context=CTX)

    def execute(self, context):
        context.scene.pitcher.threshold = self.angle
        return {'FINISHED'}


class VIEW3D_PT_pitcher(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Pitcher"
    bl_label = "Overhang View"
    bl_translation_context = CTX

    def draw_header(self, context):
        self.layout.prop(context.scene.pitcher, "enabled", text="")

    def draw(self, context):
        s = context.scene.pitcher
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.active = s.enabled

        layout.row().prop(s, "mode", expand=True)
        col = layout.column()
        col.prop(s, "method")
        sub = col.column()
        sub.active = s.method == 'SHADER' or context.mode == 'SCULPT'
        sub.prop(s, "exact_colors")
        col = layout.column()
        col.prop(s, "threshold")
        row = col.row(align=True)
        row.use_property_split = False
        for deg in (30, 45, 55, 60):
            op = row.operator(PITCHER_OT_preset.bl_idname, text=f"{deg}°", translate=False)
            op.angle = math.radians(deg)
        if s.mode == 'GRADIENT':
            col.prop(s, "step")
        col.prop(s, "only_selected")

        col = layout.column(heading="Print Bed", heading_ctxt=CTX)
        col.prop(s, "bed_highlight", text="Highlight", text_ctxt=CTX)
        sub = col.column()
        sub.active = s.bed_highlight
        sub.prop(s, "bed_mode", text="Height", text_ctxt=CTX)
        sub.prop(s, "bed_tolerance")

        if context.mode == 'EDIT_MESH':
            ob = context.edit_object
            box = layout.box()
            box.use_property_split = False
            bm = bmesh.from_edit_mesh(ob.data)
            f = bm.faces.active
            if f is not None:
                nm = ob.matrix_world.to_3x3().inverted_safe().transposed()
                theta = facet_theta(nm @ f.normal)
                box.label(text="Active Face:", text_ctxt=CTX, icon='FACESEL')
                box.label(text=describe_theta(theta, math.degrees(s.threshold)))
            else:
                box.label(text="No Active Face", text_ctxt=CTX, icon='FACESEL')
            box.operator(PITCHER_OT_select_overhangs.bl_idname, icon='RESTRICT_SELECT_OFF')


class VIEW3D_PT_pitcher_display(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Pitcher"
    bl_label = "Display"
    bl_translation_context = CTX
    bl_parent_id = "VIEW3D_PT_pitcher"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        s = context.scene.pitcher
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        col = layout.column()
        col.prop(s, "show_legend")
        col.prop(s, "opacity")
        col.prop(s, "shading")
        col.prop(s, "depth_offset")

        col = layout.column(heading="Colors", heading_ctxt=CTX)
        if s.mode == 'GRADIENT':
            for name in ("color_crit_lo", "color_crit_hi", "color_ok_lo",
                         "color_ok_hi", "color_top"):
                col.prop(s, name)
        else:
            col.prop(s, "color_neutral")
            col.prop(s, "color_overhang")
        col.prop(s, "color_bed")


def _draw_header_toggle(self, context):
    s = getattr(context.scene, "pitcher", None)
    if s is not None:
        self.layout.prop(s, "enabled", text="", icon='NORMALS_FACE')


classes = (
    PITCHER_OT_select_overhangs,
    PITCHER_OT_preset,
    VIEW3D_PT_pitcher,
    VIEW3D_PT_pitcher_display,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.VIEW3D_HT_header.append(_draw_header_toggle)


def unregister():
    bpy.types.VIEW3D_HT_header.remove(_draw_header_toggle)
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
