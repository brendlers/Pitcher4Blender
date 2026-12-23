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

* **Als Extension bauen:**
  ```powershell
  mkdir dist
  & "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --factory-startup `
      --command extension build --source-dir pitcher --output-dir dist
  ```
  Die fertige `dist/pitcher-0.1.0.zip` installiert man in Blender über *Bearbeiten › Einstellungen ›
  Get Extensions › ▾ › Install from Disk…*
* **Zum Entwickeln:** den Ordner `pitcher` in ein Repository für lokale
  Extensions legen oder verlinken.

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

## Zwei Methoden

| Methode | Wann | Wie |
|---------|------|-----|
| Overlay | Objekt-/Edit-Modus, Solid-Ansicht | eigener GPU-Shader zeichnet eine eingefärbte Kopie des ausgewerteten Meshes |
| Live-Shader | Sculpt-Modus (oder immer, Methode *Immer Shader*) | Material-Override der View-Layer in der Material-Vorschau; Blender färbt die aktuelle Oberfläche selbst |

Das Overlay funktioniert beim Sculpten nicht, weil Blender dort die Oberfläche direkt zeichnet
und Geometrieänderungen während des Strichs nicht meldet. Die Kopie wäre dann veraltet.

Für den Live-Shader ändert Pitcher vorübergehend drei Dinge:

* den Material-Override der View-Layer,
* die Viewport-Schattierung (Solid → Material-Vorschau),
* bei *Exakte Farben* die Farbtransformation (AgX → Standard), weil AgX die Farben verfälscht.

Alles wird beim Verlassen des Sculpt-Modus, beim Ausschalten und **vor jedem Speichern**
zurückgesetzt. In der .blend-Datei landet davon nichts. Beim Live-Shader liegt das Druckbett
für alle Objekte gemeinsam unter dem tiefsten Punkt der Szene. Er wird beim Wechsel in den
Sculpt-Modus bestimmt.

## Winkel-Konvention

Θ ist der Winkel zwischen der Facetten-Normalen und der Richtung senkrecht nach unten:

| Θ     | Fläche                   | Neigung zur Horizontalen |
|-------|--------------------------|--------------------------|
| 0°    | waagerechte Decke        | 0° (schlimmster Überhang) |
| 45°   | 45°-Überhang             | 45°                      |
| 90°   | senkrechte Wand          | 90°                      |
| 180°  | waagerechte Oberseite    | 0° (nach oben)           |

Ein Überhang braucht Support, wenn Θ < Grenzwinkel. Das ist dieselbe Regel wie in den
Slicern: „Support für Überhänge, deren Neigungswinkel unter dem Schwellwert liegt“.
Bewertet werden die flachen Dreiecksnormalen des ausgewerteten Meshes
(inkl. Modifier), also genau die Geometrie, die als STL/3MF exportiert wird.

## Warum kein echtes MatCap?

Ein MatCap färbt nach der Normalen *relativ zur Kamera*. Beim Drehen der Ansicht
würden die Farben mitwandern, und der Winkel zur Horizontalen ließe sich so nicht
darstellen. Pitcher zeichnet deshalb mit einem eigenen GPU-Shader, der mit
Welt-Normalen rechnet. Er nutzt nur eine MatCap-ähnliche Schattierung (Regler
*Schattierung*), damit die Form lesbar bleibt.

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
