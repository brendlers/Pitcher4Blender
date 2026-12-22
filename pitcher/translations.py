# SPDX-License-Identifier: GPL-3.0-or-later
"""UI translations.

English is the source language. Blender shows the German texts automatically
when the interface language is German (Preferences › Interface › Translation).

Short labels live in the private context ``CTX`` so that they never replace
Blender's own translation of common words such as "Display" or "Height".
Tooltips are looked up in the default context, so they are registered in both.
"""

import bpy

CTX = "Pitcher"

# Labels: property names, enum items, panels, operators, layout texts, legend.
_LABELS = {
    "de_DE": {
        # Panels, header toggle
        "Overhang View": "Überhang-Ansicht",
        "Display": "Anzeige",
        # Main settings
        "Method": "Methode",
        "Automatic": "Automatisch",
        "Always Shader": "Immer Shader",
        "Exact Colors": "Exakte Farben",
        "Style": "Darstellung",
        "Gradient": "Verlauf",
        "Slicer": "Slicer",
        "Threshold Angle": "Grenzwinkel",
        "Color Steps": "Farbstufen",
        "Only Selected": "Nur Auswahl",
        # Print bed
        "Print Bed": "Druckbett",
        "Mark Print Bed": "Druckbett markieren",
        "Highlight": "Markieren",
        "Height": "Höhe",
        "Lowest Point (All)": "Tiefster Punkt (alle)",
        "Lowest Point (Per Object)": "Tiefster Punkt (je Objekt)",
        "Z = 0": "Z = 0",
        "Bed Tolerance": "Bett-Toleranz",
        # Display
        "Legend": "Legende",
        "Opacity": "Deckkraft",
        "Shading": "Schattierung",
        "Depth Offset": "Tiefen-Offset",
        "Colors": "Farben",
        "Overhang 0°": "Überhang 0°",
        "Overhang at Threshold": "Überhang am Grenzwinkel",
        "Printable from Threshold": "Druckbar ab Grenzwinkel",
        "Vertical Wall": "Senkrechte Wand",
        "Top Side": "Oberseite",
        "On the Bed": "Auf dem Bett",
        "Neutral (Slicer)": "Neutral (Slicer)",
        "Overhang (Slicer)": "Überhang (Slicer)",
        # Edit mode box and operators
        "Active Face:": "Aktive Fläche:",
        "No Active Face": "Keine aktive Fläche",
        "Select Overhangs": "Überhänge auswählen",
        "Extend": "Erweitern",
        "Ignore Bed": "Bett ignorieren",
        "Set Threshold Angle": "Grenzwinkel setzen",
        "Angle": "Winkel",
        "needs support": "Support nötig",
        "printable": "druckbar",
        "{:.1f}° facing down – {}": "{:.1f}° nach unten – {}",
        "90° – vertical wall": "90° – senkrechte Wand",
        "{:.1f}° facing up – uncritical": "{:.1f}° nach oben – unkritisch",
        "{} overhang faces below {:.0f}° selected": "{} Überhang-Flächen unter {:.0f}° ausgewählt",
        # Legend
        "Overhangs below {:.0f}° to the horizontal need support":
            "Überhang unter {:.0f}° zur Horizontalen braucht Support",
        "Slope to the horizontal  ·  threshold angle {:.0f}°":
            "Neigung zur Horizontalen  ·  Grenzwinkel {:.0f}°",
        "facing down (ceiling)  →  wall  →  facing up (top side)":
            "nach unten (Decke)  →  Wand  →  nach oben (Deckfläche)",
    },
}

# Tooltips: property, enum item and operator descriptions.
_TIPS = {
    "de_DE": {
        "Color the slope to the horizontal in the 3D Viewport (like a slicer)":
            "Neigung zur Horizontalen im 3D-Viewport einfärben (wie im Slicer)",
        "Overlay in Solid mode; in Sculpt Mode switch to the live shader "
        "(Material Preview) so the colors follow every brush stroke":
            "Overlay im Solid-Modus; im Sculpt-Modus automatisch Live-Shader "
            "(Material-Vorschau), damit die Farben jedem Pinselstrich folgen",
        "Always color via a material override in Material Preview":
            "Immer per Material-Override in der Material-Vorschau einfärben",
        "While the live shader is active, set the view transform to 'Standard' "
        "(AgX would distort the colors). Restored afterwards":
            "Während der Live-Shader aktiv ist, die Farbtransformation auf 'Standard' stellen "
            "(AgX würde die Farben verfälschen). Wird danach wiederhergestellt",
        "Every angle gets its own color (0° ceiling … 90° wall … top side)":
            "Jeder Winkel bekommt eine eigene Farbe (0° Decke … 90° Wand … Oberseite)",
        "Like the overhang highlight in OrcaSlicer/PrusaSlicer: "
        "only faces below the threshold angle are marked":
            "Wie die Überhang-Hervorhebung in OrcaSlicer/PrusaSlicer: "
            "nur Flächen unter dem Grenzwinkel werden markiert",
        "Overhangs whose slope to the horizontal is smaller than this need support "
        "(same as the slicer's overhang threshold)":
            "Überhänge, deren Neigung zur Horizontalen kleiner ist, brauchen Support "
            "(entspricht dem Überhang-Schwellwinkel im Slicer)",
        "Group angles into steps of this width (0 = smooth gradient)":
            "Winkel in Stufen dieser Breite zusammenfassen (0 = stufenloser Verlauf)",
        "Color only selected objects":
            "Nur ausgewählte Objekte einfärben",
        "Downward-facing faces that rest on the print bed need no support":
            "Nach unten zeigende Flächen, die auf dem Druckbett liegen, brauchen keinen Support",
        "All displayed objects form one print; "
        "the bed lies below the lowest point of all of them":
            "Alle angezeigten Objekte bilden zusammen einen Druck; "
            "das Bett liegt unter dem tiefsten Punkt von allen",
        "Each object is placed on the bed on its own, like in a slicer":
            "Jedes Objekt wird wie im Slicer einzeln aufs Bett gelegt",
        "The print bed is the XY plane of the scene":
            "Das Druckbett ist die XY-Ebene der Szene",
        "Height above the bed up to which faces still count as resting on it":
            "Höhe über dem Bett, bis zu der Flächen noch als aufliegend gelten",
        "Strength of the MatCap-like lighting":
            "Stärke der MatCap-artigen Beleuchtung",
        "Moves the coloring slightly toward the camera so that it does not "
        "flicker against the regular display":
            "Schiebt die Einfärbung minimal zur Kamera, damit sie nicht mit der "
            "normalen Darstellung flimmert",
        "Horizontal ceiling (worst overhang)":
            "Waagerechte Decke (schlimmster Überhang)",
        "Horizontal, upward-facing face":
            "Waagerechte, nach oben zeigende Fläche",
        "Select all faces whose overhang is flatter than the threshold angle":
            "Alle Flächen auswählen, deren Überhang flacher ist als der Grenzwinkel",
        "Do not select faces that rest on the print bed":
            "Flächen, die auf dem Druckbett liegen, nicht auswählen",
        "Set the threshold angle":
            "Grenzwinkel setzen",
    },
}


def _build():
    out = {}
    for locale, labels in _LABELS.items():
        d = out.setdefault(locale, {})
        for msgid, msgstr in labels.items():
            d[(CTX, msgid)] = msgstr
    for locale, tips in _TIPS.items():
        d = out.setdefault(locale, {})
        for msgid, msgstr in tips.items():
            d[("*", msgid)] = msgstr
            d[(CTX, msgid)] = msgstr
    return out


translations_dict = _build()


def register():
    bpy.app.translations.register(__package__, translations_dict)


def unregister():
    bpy.app.translations.unregister(__package__)
