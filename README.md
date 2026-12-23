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

1. Download **[pitcher-0.1.0.zip](https://github.com/brendlers/Pitcher4Blender/raw/main/dist/pitcher-0.1.0.zip)**.
2. In Blender, open *Edit › Preferences › Get Extensions › ▾ › Install from Disk…*
   and select the downloaded zip. Do not unpack it.

**For development:** put or link the `pitcher` folder into a local extensions repository.
To rebuild the zip:
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --factory-startup `
    --command extension build --source-dir pitcher --output-dir dist
```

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

## Why? What it is for?

While sculpting for 3d printing it is nice to have soe feedback on surface angles.
There is a very nice plugin already availabe, but this plugin is lacking the support
for color overlays or live feedback. This plugin solves those two issues.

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
