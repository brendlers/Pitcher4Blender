# SPDX-License-Identifier: GPL-3.0-or-later
"""Pitcher – overhang view for 3D printing.

Colours every facet by its angle to the horizontal plane, the way
OrcaSlicer / PrusaSlicer judge overhangs, directly in the Blender viewport.
"""

bl_info = {
    "name": "Pitcher – Overhang View",
    "description": "Shows the slope to the horizontal like a 3D printing slicer",
    "author": "Pitcher Developers",
    "version": (0, 1, 0),
    "blender": (4, 2, 0),
    "location": "3D Viewport > Sidebar (N) > Pitcher, header toggle",
    "category": "3D View",
}

if "properties" in locals():
    import importlib
    importlib.reload(translations)  # noqa: F821
    importlib.reload(properties)  # noqa: F821
    importlib.reload(shader)      # noqa: F821
    importlib.reload(material)    # noqa: F821
    importlib.reload(overlay)     # noqa: F821
    importlib.reload(ui)          # noqa: F821
else:
    from . import translations, properties, shader, material, overlay, ui


def register():
    translations.register()
    properties.register()
    ui.register()
    overlay.register()
    material.register()


def unregister():
    material.unregister()
    overlay.unregister()
    ui.unregister()
    properties.unregister()
    translations.unregister()
