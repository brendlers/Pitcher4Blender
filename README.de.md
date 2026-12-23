# Pitcher – Überhang-Ansicht für Blender

*[English](README.md) · Deutsch*

Färbt jedes Dreieck eines Objekts nach seiner **Neigung zur Horizontalen** ein,
so wie ein 3D-Druck-Slicer (OrcaSlicer, PrusaSlicer) Überhänge bewertet –
live im 3D-Viewport, ohne Materialien oder Objekte zu verändern.

## Beispiele

**Grenzwinkel verändern** ([MP4](media/threshold-angle.mp4))

![Grenzwinkel verändern](media/threshold-angle.gif)

**Live-Aktualisierung im Sculpt- und Edit-Modus** ([MP4](media/live-update-sculpt-edit.mp4))

![Live-Aktualisierung im Sculpt- und Edit-Modus](media/live-update-sculpt-edit.gif)

## Installation

Zielversion ist Blender 5.3; das Manifest erlaubt Blender ab 4.2.

1. **[pitcher-0.1.0.zip](https://github.com/brendlers/Pitcher4Blender/raw/main/dist/pitcher-0.1.0.zip)** herunterladen.
2. In Blender *Bearbeiten › Einstellungen › Get Extensions › ▾ › Install from Disk…*
   öffnen und die heruntergeladene Zip auswählen. Nicht entpacken.

**Zum Entwickeln:** den Ordner `pitcher` in ein Repository für lokale Extensions
legen oder verlinken. Die Zip neu bauen:
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --factory-startup `
    --command extension build --source-dir pitcher --output-dir dist
```

## Sprache

Pitcher bringt eine englische und eine deutsche Oberfläche mit; es gibt nur ein Paket.
Blender zeigt automatisch die deutschen Texte, wenn unter *Bearbeiten › Einstellungen ›
Oberfläche › Übersetzung* Deutsch eingestellt und *Oberfläche* (für Tooltips auch
*Tooltips*) angehakt ist. Bei jeder anderen Sprache erscheint Pitcher auf Englisch.

## Bedienung

* Schalter im Viewport-Header (Symbol „Flächennormalen“) oder
  Seitenleiste **N › Pitcher**.
* **Verlauf:** jeder Winkel hat eine eigene Farbe
  (rot = waagerechte Decke … gelb ab Grenzwinkel … grün = senkrechte Wand … blau = Oberseite).
  Über *Farbstufen* lassen sich die Winkel in Stufen zusammenfassen, z. B. 10°.
* **Slicer:** grauer Körper; rot nur dort, wo der Slicer Support erzeugen würde.
* **Grenzwinkel:** auf denselben Wert stellen wie im Slicer
  (Orca: *Support › Schwellenwinkel*, Prusa: *Stützmaterial › Überhangschwelle*).
* **Druckbett:** nach unten zeigende Flächen auf Höhe des Druckbetts werden violett
  markiert, weil sie keinen Support brauchen. Das Bett liegt wahlweise unter
  dem tiefsten Punkt aller angezeigten Objekte, unter jedem einzelnen Objekt oder bei Z = 0.
* **Edit Mode:** Die Seitenleiste zeigt den Winkel der aktiven Fläche.
  *Überhänge auswählen* markiert alle Flächen unter dem Grenzwinkel.
* **Sculpt Mode:** Pitcher wechselt automatisch zum *Live-Shader*. Die Färbung folgt
  dann jedem Pinselstrich, auch mit Multires und Dyntopo (siehe unten).

## Warum? Für was ist das Plugin?

Während man für 3D Druck modelliert, ist es schön, wenn man Feedback für den Oberflächenwinkel erhält.
Es gibt son ein sehr schönes Plugin für 3D Druck, allerdings bietet das Plugin keine farbigen Overlays
und hat auch kein Live-Feedback. Dieses Plugin löst diese Probleme.

## Hinweise

* Die Einfärbung ist ein Viewport-Overlay. Wenn die Overlays des Viewports
  ausgeschaltet sind, ist sie unsichtbar.
* Flimmert die Einfärbung gegen die normale Darstellung, *Anzeige › Tiefen-Offset* erhöhen.

## Aufbau

| Datei | Inhalt |
|-------|--------|
| `pitcher/shader.py` | GLSL-Shader, Parameterblock, Python-Kopie des Farbverlaufs (für die Legende) |
| `pitcher/overlay.py` | GPU-Batches pro Objekt, Cache, Draw-Handler, Legende |
| `pitcher/material.py` | Live-Shader: Node-Material, Override, Umschalten/Wiederherstellen |
| `pitcher/properties.py` | Einstellungen (`scene.pitcher`) |
| `pitcher/ui.py` | Seitenleiste, Header-Schalter, Operatoren |
| `pitcher/translations.py` | Deutsche Übersetzung der Oberfläche |

## Lizenz

Copyright (C) 2026 Sebastian R.R.T. Brendler

GNU General Public License v3.0 oder neuer (GPL-3.0-or-later) – siehe [LICENSE](LICENSE).
