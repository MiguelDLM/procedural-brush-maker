# Procedural Brush Maker (Blender 5.0+ Extension)

<p align="center">
  <img src="image.png" alt="Brush Maker Preview" width="100%">
</p>

<p align="center">
  <a href="https://github.com/MiguelDLM/procedural-brush-maker/releases">
    <img src="https://img.shields.io/github/v/release/MiguelDLM/procedural-brush-maker?style=for-the-badge&logo=github" alt="GitHub release (latest by date)">
  </a>
  <a href="https://github.com/MiguelDLM/procedural-brush-maker/releases">
    <img src="https://img.shields.io/github/downloads/MiguelDLM/procedural-brush-maker/total?style=for-the-badge&logo=github&color=blue" alt="GitHub all releases">
  </a>
  <a href="https://www.blender.org/">
    <img src="https://img.shields.io/badge/Blender-5.0%2B-orange?style=for-the-badge&logo=blender" alt="Blender Version">
  </a>
  <a href="https://www.gnu.org/licenses/gpl-3.0">
    <img src="https://img.shields.io/badge/License-GPLv3-blue?style=for-the-badge" alt="License: GPL v3">
  </a>
</p>

---

**Brush Maker** is a Blender extension designed for Blender 5.0 and newer. It automates the process of batch-creating, capturing, and organizing custom sculpting brushes from alpha textures, heightmaps, and procedural patterns.

Rather than manually importing textures, setting up brush types, defining falloff, adjusting mapping modes, baking stamps, and marking brushes as assets one-by-one, **Brush Maker** does all of this in a single click from a user-friendly UI panel in the 3D Viewport.

---

### Key Features

*   **Procedural Alpha Generator:** Design custom noise and math patterns directly in Blender — Perlin Noise, Turbulence, Voronoi Cells, Cracks, Bumps/Nodules, Pores/Skin, Scales, Bricks/Tiles, Hair/Fiber, Waves/Rings, Scratches/Claws, Diamond/Floor, and Radial Gradients. Fine-tune scale, detail, contrast, brightness, inversion, and edge fade.
*   **Live Preview:** Procedural patterns render a live 128px thumbnail that updates automatically as you tweak any parameter, so you always see what you are building before committing.
*   **Surface Stamp (Heightmap Capture):** Select faces on a scanned/sculpted mesh and bake their surface height into an alpha + brush via raycasting — ideal for reusing real cracks, pores, and details captured from photogrammetry models.
*   **Soft Edge Vignettes:** Automatically applies a smooth radial vignette fade (configurable power) to procedural and stamp textures so they blend seamlessly into the sculpt mesh surface without harsh box edges.
*   **Batch Scanning:** Scan an entire folder for alpha textures (`.png`, `.jpg`, `.jpeg`, `.tga`, `.tiff`, `.tif`, `.exr`, `.psd`, `.bmp`).
*   **Interactive File Selection:** Scan results populate a list with checkboxes, letting you choose exactly which alphas to load.
*   **Dynamic Asset System Integration:** Generates brushes and automatically marks them as Asset Browser assets.
*   **Custom Preview Thumbnails:** Uses each alpha's original image file (or generated procedural png) to generate its asset thumbnail, making your Asset Browser look clean and readable immediately.
*   **Library Selection:** Choose to save brushes locally (within the active `.blend` file) or publish them straight to any configured external User Asset Library.
*   **Full Customization:** Control brush base types (Draw, Crease, Clay, etc.), stroke methods (Anchored, Space, Drag Dot), spacing, mapping projection (Area Plane, View Plane, Stencil), strength (with tablet pressure), size, and falloff presets before generation.
*   **Modern Blender 5.0+ Support:** Built on the modern Python API and using the new `blender_manifest.toml` packaging system.

---

## Installation

Because this is a modern Blender extension, you can install it using Blender's new extension system:

### Standard Installation (ZIP)
1. Download or package the project files as a `.zip` archive (ensure `blender_manifest.toml` is at the root of the zip file).
2. Open Blender 5.0+.
3. Navigate to **Edit > Preferences > Get Extensions** (or **Extensions**).
4. Click the dropdown menu at the top-right of the Extensions panel (represented by a down arrow/gear icon) and select **Install from Disk...**
5. Select the packaged `.zip` file.
6. The extension is now installed and active!

---

## Developer Guide

If you want to modify, run, or develop the extension locally:

> [!WARNING]
> **Python Module Naming & Hyphens (Folder Renaming Required)**
> Python module names cannot contain hyphens (`-`). If your workspace directory is named `brush-maker`, VS Code's Blender Development extension will link it as `brush-maker`. Blender's extension loader skips this folder with the warning: `is not a supported module name, skipping`.
> 
> **To resolve this, you must rename your project folder on disk to use an underscore:**
> 1. Close VS Code.
> 2. Rename the directory from `/path/to/brush-maker` to `/path/to/brush_maker`.
> 3. Open the renamed folder `/path/to/brush_maker` in VS Code.
> 4. Start the Blender Development link. It will now load successfully.

### 1. Linking Directory to Blender
To avoid constantly re-zipping the extension during development, you can register the development folder directly as a local repository:
1. Open Blender 5.0+.
2. Go to **Edit > Preferences > System**.
3. Under the **File Paths** section, find **Asset Libraries**.
4. In the **Extensions** section of preferences, click the gear icon and add a **Local Repository** pointing directly to your local development folder (e.g. `/path/to/brush_maker`).
5. You can now enable and reload the extension on-the-fly.

### 2. File Structure
*   [blender_manifest.toml](blender_manifest.toml): Manifest file containing extension metadata, minimum Blender version, license, and required permissions (`files`).
*   [__init__.py](__init__.py): Entry point for registration and submodule reloading.
*   [properties.py](properties.py): Handles property registrations (dynamic asset libraries search, settings inputs, file list collection).
*   [operators.py](operators.py): Implements scanning directories, batch importing images, applying brush configurations, and marking/saving assets.
*   [ui.py](ui.py): Custom UIList draw methods and 3D Viewport sidebar panel layout.

### 3. Packaging Command
To package your extension for release, run Blender in command-line mode:
```bash
blender --command extension build --source /path/to/brush_maker
```
This generates a `.zip` file named `brush_maker-1.0.0.zip` ready for distribution.

---

## How to Use

1. Enter **Sculpt Mode** (or **Edit Mode**, required for the Stamp tab) in the 3D Viewport.
2. Open the Sidebar by pressing **`N`** on your keyboard.
3. Click on the **Brush Maker** tab.
4. Select one of the three tabs at the top of the panel:

### Tab 1: Import Files
1. Set the path to your **Alphas Folder** containing your texture images.
2. Click **Scan Folder**. The panel will populate with the list of detected images.
3. Check/uncheck the boxes next to the textures you want to import. Use **All**, **None**, or **Invert** for batch selection.
4. Configure the **Brush Template & Settings** (Prefix, Base type, Stroke method, Mapping, Tablet pressure toggles, Asset Browser catalog and library target).
5. Click **Generate Brushes** to batch create them.

### Tab 2: Procedural Generator
1. Ensure you have an **Output Directory** selected (the folder where the generated PNG will be written).
2. Set the **Alpha Name** (e.g. `My_Rock_Noise`).
3. Choose a **Pattern Type** (Noise, Turbulence, Voronoi, Cracks, Bumps, Pores, Scales, Bricks, Hair, Waves, Scratches, Diamond, or Radial Gradient) and **Resolution**.
4. Adjust pattern parameters: **Scale / Freq**, **Detail** (octaves / waviness / mortar / ring sharpness / scratch count depending on pattern), **Contrast**, **Brightness**, and **Inversion**. The **Live Preview** updates automatically.
5. Enable **Radial Edge Fade** (recommended) and adjust the **Fade Power** exponent to control how wide the center of the brush stamp is.
6. Configure the target **Brush Settings** below.
7. Click **Generate Procedural Brush**. The texture PNG is created and saved, the scanned file list updates, and the brush is registered and configured instantly as a new asset!

### Tab 3: Stamp (Surface Heightmap Capture)
Capture real surface detail from a scanned/sculpted mesh into an alpha + brush.

**Step-by-step (recommended Face Set workflow):**
1. Enter **Sculpt Mode** with your scanned/detailed mesh active.
2. **Create a Face Set over the area you want to capture.** A Face Set is just a named group of faces. Easiest ways:
   * Paint one with the **Draw Face Sets** tool (in the toolbar, `T`), painting over the cracks/pores/detail; or
   * Use **Face Sets ▸ Init Face Sets** in the header menu and pick a method (e.g. *Face Set From Visible*, *By Normals*).
3. **Isolate that Face Set:** hover the mouse over it and press **`Shift+H`** (*Hide Inactive Face Sets*). The rest of the mesh hides, leaving only your region visible. (Plain `H` does the opposite — it *hides* the hovered face set; `Alt+H` shows everything again.) Note: this needs at least two Face Sets (your painted one plus the default rest); if the whole mesh is a single Face Set there is nothing to isolate.
4. Open the **N** sidebar ▸ **Brush Maker** ▸ **Stamp** tab. With **Region Source = Visible / Face Set**, the panel shows how many faces are visible (your isolated region).
5. Set **Projection**:
   * **Current View (recommended):** orbit the viewport so you are looking **straight at the detail, head-on**. The capture is taken from that camera angle. This always works, even on curved regions.
   * **Average Normal:** projects along the region's average normal — only reliable for a flat, isolated patch.
6. Ensure an **Output Directory** is set, then set **Alpha Name** and **Resolution** (256 is a good balance; 512+ is slower).
7. Adjust **Border Padding**, **Contrast**, **Brightness**, **Edge Smoothing** (feathers the silhouette so the stamp blends instead of ending in a hard line), and **Invert Height** (turns recesses like cracks into carving strokes). Optionally enable **Radial Edge Fade**.
8. Click **Capture Stamp & Create Brush**. It runs **in the background** (progress % shows in the header, **ESC** cancels), bakes the heightmap to a PNG, shows it in **Last Capture**, and creates the brush as an asset. The report shows the **coverage %**.

> **Getting just a thin line / streak?** That means the projection is grazing the surface (looking along it instead of at it). Set **Projection = Current View** and orbit so the detail faces you directly. If coverage is under 8% the capture is rejected with a hint instead of producing a bad stamp.

**Region Source** alternatives:
*   **Visible / Face Set:** captures the currently visible faces (the isolated Face Set). If nothing is isolated, the whole object is captured.
*   **Face Selection (Edit Mode) — simplest & most reliable:** if isolating Face Sets gives you trouble, just enter **Edit Mode**, switch to **Face select** (`3`), select the faces you want, set **Region Source = Face Selection**, and capture. No hiding/isolating required — exactly the selected faces are used.

