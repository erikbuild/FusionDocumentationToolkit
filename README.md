# FusionDocumentationToolkit

![Version 1.0](https://img.shields.io/badge/version-1.0-blue)

A Fusion 360 add-in for documentation and assembly-manual workflows: a one-click visual-style preset toggle, hotkey-friendly viewport image capture with auto-numbered filenames and embedded DPI metadata, and a custom toolbar panel.

![Demo](demo.gif)

## Install

1. [Download FusionDocumentationToolkit-1.0.1.zip](https://github.com/erikbuild/FusionDocumentationToolkit/releases/download/v1.0.1/FusionDocumentationToolkit-1.0.1.zip) and unzip it.
2. Copy the `erikbuild-FusionDocumentationToolkit` folder from it into Fusion's add-ins folder. Copy the folder itself, not just the files in it.

   | OS | Add-ins folder |
   |---|---|
   | macOS | `~/Library/Application Support/Autodesk/Autodesk Fusion 360/API/AddIns/` |
   | Windows | `%AppData%\Autodesk\Autodesk Fusion 360\API\AddIns\` |

   The add-in should work on Windows, but this version has only been tested on macOS.

3. In Fusion, open **Utilities → Add-Ins** or press `Shift+S`. Find **erikbuild-FusionDocumentationToolkit** in the list and turn on its **Run** switch. **Run on Startup** is already ticked, so the add-in starts with Fusion from then on.

Six buttons land on a new **DOCUMENTATION** panel on the **Solid** tab.

To run the add-in from a clone instead, give the clone's folder the add-in's name and link it with the **+** button in **Utilities → Add-Ins**:

```
git clone https://github.com/erikbuild/FusionDocumentationToolkit.git erikbuild-FusionDocumentationToolkit
```

## Assign a hotkey to Capture Image

This is the headline workflow — pressing one key combo to fire a screenshot. Fusion's API can't bind shortcuts programmatically, so do it once via the UI:

1. On the **DOCUMENTATION** panel, click the **dropdown arrow** next to the panel label.
2. Hover over **Capture Image** in the dropdown.
3. Click the **⋯** (three-dot menu) that appears on the right.
4. Choose **Change Keyboard Shortcut**.
5. Press the key combo — `Control+Shift+S` is a good default.

Repeat for **Configure Capture** if you want a separate shortcut for the settings dialog.

## Use

| Button | What it does |
|---|---|
| **Voron-style Mode Switch** | Toggles between the bundled Voron-style visual preset and Fusion defaults. |
| **Capture Image** | Silent capture. First press of each Fusion session prompts for an output folder; later presses save auto-numbered files (`capture_001.png`, `capture_002.png`, …) with DPI metadata embedded. Status logs to the Text Commands palette. |
| **Configure Capture** | Edit per-session capture settings: folder, dimensions, format (PNG/JPG), DPI, transparent background, anti-aliasing. |
| **Explode Fasteners** | Copies the selected fasteners 20mm out along their insertion axes and hides the originals — empty-hole shots without moving the assembly. Direction is inferred from the fastener's geometry. |
| **Flip Last Explode** | Re-lifts the most recent explode batch to the opposite side, for when the direction guess is wrong. |
| **Restore Fasteners** | Deletes all exploded copies and unhides the originals, across every outstanding batch. |

## Configuration

All settings live in `config.json` next to the source. Edit and re-run the add-in to apply. An update replaces that file, so keep a copy of your own presets and settings. Notable keys:

- `capture.default_dpi` — DPI metadata for saved files (default `300`).
- `capture.default_width` / `default_height` — pixel size, 108–4000.
- `capture.default_format` — `"png"` or `"jpg"`.
- `presets.voron.commands` / `presets.default.commands` — Fusion text commands applied when toggling. Edit to build your own preset.
- `panel_name` — toolbar panel label (default `DOCUMENTATION`).
- `explode.distance_mm` — how far Explode Fasteners lifts copies (default `20`, clamped 1–500).

The bundled `voron` preset matches the Voron Design Team's recommended assembly-manual settings: Photobooth environment, wireframe with visible edges only, ambient occlusion on, ground plane / shadow / reflection off, orthographic camera. One setting the API can't script is **Hidden Edge Dimming** — set it to 0% once in Fusion's Preferences and leave it.

If you unpin one of the buttons in the toolbar, it stays unpinned when Fusion restarts. An update may pin it again.

## License

[MIT + Commons Clause](LICENSE) — © Erik Reynolds ([@erikbuild](https://github.com/erikbuild))
