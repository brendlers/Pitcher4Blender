# SPDX-License-Identifier: GPL-3.0-or-later
import math

import bpy
from bpy.props import (
    BoolProperty,
    EnumProperty,
    FloatProperty,
    FloatVectorProperty,
)

from .translations import CTX


def _redraw(_self=None, context=None):
    from . import material
    scene = bpy.context.scene if context is None else context.scene
    if scene is not None:
        material.sync(scene)
    wm = bpy.context.window_manager if context is None else context.window_manager
    for win in wm.windows:
        for area in win.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


def _on_enabled(self, context):
    if not self.enabled:
        from . import overlay
        overlay.clear_cache()
    _redraw(self, context)


def _on_geometry_setting(self, context):
    # Bed reference changed -> cached bed heights are stale.
    from . import overlay
    overlay.clear_bed_cache()
    _redraw(self, context)


def _color(name, default, desc=""):
    return FloatVectorProperty(
        translation_context=CTX,
        name=name, description=desc, subtype='COLOR_GAMMA', size=3,
        min=0.0, max=1.0, default=default, update=_redraw,
    )


class PitcherSettings(bpy.types.PropertyGroup):
    enabled: BoolProperty(
        translation_context=CTX,
        name="Overhang View",
        description="Color the slope to the horizontal in the 3D Viewport (like a slicer)",
        default=False, update=_on_enabled,
    )
    method: EnumProperty(
        translation_context=CTX,
        name="Method",
        items=(
            ('AUTO', "Automatic", "Overlay in Solid mode; in Sculpt Mode switch to the live shader "
                                  "(Material Preview) so the colors follow every brush stroke"),
            ('SHADER', "Always Shader", "Always color via a material override in Material Preview"),
        ),
        default='AUTO', update=_redraw,
    )
    exact_colors: BoolProperty(
        translation_context=CTX,
        name="Exact Colors",
        description="While the live shader is active, set the view transform to 'Standard' "
                    "(AgX would distort the colors). Restored afterwards",
        default=True, update=_redraw,
    )
    mode: EnumProperty(
        translation_context=CTX,
        name="Style",
        items=(
            ('GRADIENT', "Gradient", "Every angle gets its own color (0° ceiling … 90° wall … top side)"),
            ('SLICER', "Slicer", "Like the overhang highlight in OrcaSlicer/PrusaSlicer: "
                                 "only faces below the threshold angle are marked"),
        ),
        default='GRADIENT', update=_redraw,
    )
    threshold: FloatProperty(
        translation_context=CTX,
        name="Threshold Angle",
        description="Overhangs whose slope to the horizontal is smaller than this need support "
                    "(same as the slicer's overhang threshold)",
        subtype='ANGLE', min=0.0, max=math.radians(90.0),
        default=math.radians(45.0), update=_redraw,
    )
    step: FloatProperty(
        translation_context=CTX,
        name="Color Steps",
        description="Group angles into steps of this width (0 = smooth gradient)",
        subtype='ANGLE', min=0.0, max=math.radians(45.0),
        default=0.0, update=_redraw,
    )
    only_selected: BoolProperty(
        translation_context=CTX,
        name="Only Selected", description="Color only selected objects",
        default=False, update=_redraw,
    )

    bed_highlight: BoolProperty(
        translation_context=CTX,
        name="Mark Print Bed",
        description="Downward-facing faces that rest on the print bed need no support",
        default=True, update=_redraw,
    )
    bed_mode: EnumProperty(
        translation_context=CTX,
        name="Print Bed",
        items=(
            ('SCENE', "Lowest Point (All)", "All displayed objects form one print; "
                                            "the bed lies below the lowest point of all of them"),
            ('OBJECT', "Lowest Point (Per Object)", "Each object is placed on the bed on its own, "
                                                    "like in a slicer"),
            ('WORLD', "Z = 0", "The print bed is the XY plane of the scene"),
        ),
        default='SCENE', update=_on_geometry_setting,
    )
    bed_tolerance: FloatProperty(
        translation_context=CTX,
        name="Bed Tolerance",
        description="Height above the bed up to which faces still count as resting on it",
        subtype='DISTANCE', min=0.0, soft_max=1.0, default=0.0001,
        precision=4, update=_redraw,
    )

    show_legend: BoolProperty(name="Legend", translation_context=CTX, default=True, update=_redraw)
    opacity: FloatProperty(
        translation_context=CTX,
        name="Opacity", subtype='FACTOR', min=0.0, max=1.0, default=0.5, update=_redraw,
    )
    shading: FloatProperty(
        translation_context=CTX,
        name="Shading", description="Strength of the MatCap-like lighting",
        subtype='FACTOR', min=0.0, max=1.0, default=0.6, update=_redraw,
    )
    depth_offset: FloatProperty(
        translation_context=CTX,
        name="Depth Offset",
        description="Moves the coloring slightly toward the camera so that it does not "
                    "flicker against the regular display",
        min=0.0, max=0.01, default=0.00002, precision=6, step=0.001, update=_redraw,
    )

    color_crit_lo: _color("Overhang 0°", (0.80, 0.02, 0.08), "Horizontal ceiling (worst overhang)")
    color_crit_hi: _color("Overhang at Threshold", (1.00, 0.50, 0.05))
    color_ok_lo: _color("Printable from Threshold", (1.00, 0.85, 0.10))
    color_ok_hi: _color("Vertical Wall", (0.30, 0.78, 0.30))
    color_top: _color("Top Side", (0.25, 0.55, 0.95), "Horizontal, upward-facing face")
    color_bed: _color("On the Bed", (0.60, 0.35, 0.85))
    color_neutral: _color("Neutral (Slicer)", (0.72, 0.72, 0.72))
    color_overhang: _color("Overhang (Slicer)", (0.90, 0.12, 0.12))


def register():
    bpy.utils.register_class(PitcherSettings)
    bpy.types.Scene.pitcher = bpy.props.PointerProperty(type=PitcherSettings)


def unregister():
    del bpy.types.Scene.pitcher
    bpy.utils.unregister_class(PitcherSettings)
