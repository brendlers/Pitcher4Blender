# Pitcher – Overhang View for Blender

*English · [Deutsch](README.de.md)*

Colors every triangle of an object by its **slope to the horizontal**, the same way a
3D printing slicer (OrcaSlicer, PrusaSlicer) judges overhangs. It works live in the
3D Viewport and changes no materials or objects.

## Examples

**Changing the threshold angle** ([MP4](media/threshold-angle.mp4))

![Changing the threshold angle](media/threshold-angle.gif)

**Live update in Sculpt and Edit Mode** ([MP4](media/live-update-sculpt-edit.mp4))

![Live update in Sculpt and Edit Mode](media/live-update-sculpt-edit.gif)

## Installation

Pitcher targets Blender 5.3. The manifest allows Blender 4.2 and later.

* **Build as an extension:**
  ```powershell
  mkdir dist
  & "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --factory-startup `
      --command extension build --source-dir pitcher --output-dir dist
  ```
  Install the resulting `dist/pitcher-0.1.0.zip` in Blender via *Edit › Preferences ›
  Get Extensions › ▾ › Install from Disk…*
* **For development:** put or link the `pitcher` folder into a local extensions repository.

## Language

Pitcher ships with an English and a German interface in a single package.
Blender shows the German texts automatically when *Edit › Preferences › Interface ›
Translation* is set to German and *Interface* (and *Tooltips* for tooltips) is enabled.
With any other language, Pitcher appears in English.

## Usage

* Toggle in the viewport header (the "face normals" icon) or in the
  sidebar **N › Pitcher**.
* **Gradient:** every angle has its own color
  (red = horizontal ceiling … yellow from the threshold angle … green = vertical wall … blue = top side).
  *Color Steps* groups the angles into bands, for example 10°.
* **Slicer:** gray body, red only where the slicer would generate support.
* **Threshold Angle:** set it to the same value as in your slicer
  (Orca: *Support › Threshold angle*, Prusa: *Support material › Overhang threshold*).
* **Print Bed:** downward-facing faces at the height of the print bed are marked purple
  because they need no support. The bed lies below the lowest point of all displayed
  objects, below each object on its own, or at Z = 0.
* **Edit Mode:** the sidebar shows the angle of the active face.
  *Select Overhangs* selects all faces below the threshold angle.
* **Sculpt Mode:** Pitcher switches to the *live shader* automatically. The coloring then
  follows every brush stroke, also with Multires and Dyntopo (see below).

## Two methods

| Method | When | How |
|--------|------|-----|
| Overlay | Object/Edit Mode, Solid shading | a custom GPU shader draws a colored copy of the evaluated mesh |
| Live shader | Sculpt Mode (or always, with method *Always Shader*) | view-layer material override in Material Preview; Blender colors the current surface itself |

The overlay does not work while sculpting, because Blender draws the surface directly there
and does not report geometry changes during a stroke. The copy would be out of date.

For the live shader, Pitcher temporarily changes three things:

* the view layer's material override,
* the viewport shading (Solid → Material Preview),
* with *Exact Colors*, the view transform (AgX → Standard), because AgX distorts the colors.

Everything is restored when you leave Sculpt Mode, when you turn the view off, and
**before every save**. None of it ends up in the .blend file. With the live shader, the
print bed is shared by all objects and lies below the lowest point of the scene. It is
measured when you enter Sculpt Mode.

## Angle convention

Θ is the angle between the facet normal and the direction straight down:

| Θ     | Face                     | Slope to the horizontal  |
|-------|--------------------------|--------------------------|
| 0°    | horizontal ceiling       | 0° (worst overhang)      |
| 45°   | 45° overhang             | 45°                      |
| 90°   | vertical wall            | 90°                      |
| 180°  | horizontal top side      | 0° (facing up)           |

An overhang needs support when Θ < threshold angle. This is the same rule the slicers use:
"support for overhangs whose slope angle is below the threshold".
Pitcher evaluates the flat triangle normals of the evaluated mesh (including modifiers),
which is exactly the geometry that gets exported as STL/3MF.

## Why not a real MatCap?

A MatCap colors by the normal *relative to the camera*. The colors would move when you
rotate the view, so it cannot show the angle to the horizontal. Pitcher therefore draws
with its own GPU shader that works with world-space normals. It only uses MatCap-like
shading (the *Shading* slider) to keep the shape readable.

## Notes

* The coloring is a viewport overlay. It is invisible when the viewport overlays are turned off.
* If the coloring flickers against the regular display, increase *Display › Depth Offset*.

## Structure

| File | Contents |
|------|----------|
| `pitcher/shader.py` | GLSL shader, parameter block, Python copy of the color ramp (for the legend) |
| `pitcher/overlay.py` | per-object GPU batches, cache, draw handlers, legend |
| `pitcher/material.py` | live shader: node material, override, switching and restoring |
| `pitcher/properties.py` | settings (`scene.pitcher`) |
| `pitcher/ui.py` | sidebar, header toggle, operators |
| `pitcher/translations.py` | German translation of the interface |

## License

Copyright (C) 2026 Sebastian R.R.T. Brendler

GNU General Public License v3.0 or later (GPL-3.0-or-later) – see [LICENSE](LICENSE).
