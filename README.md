# Brush Maker (Blender 5.0+ Extension)

**Brush Maker** is a Blender extension designed for Blender 5.0 and newer. It automates the process of batch-creating and organizing custom sculpting brushes from alpha texture images. 

Rather than manually importing textures, setting up brush types, defining falloff, adjusting mapping modes, and marking brushes as assets one-by-one, **Brush Maker** does all of this in a single click from a user-friendly UI panel in the 3D Viewport.

---

### Key Features

*   **Procedural Alpha Generator:** Design custom noise and math patterns (Perlin Noise, Voronoi Cells, soft Turbulence, Sine Stripes, Radial Gradients) directly in Blender. Fine-tune scale, contrast, brightness, inversion, and edge fade.
*   **Soft Edge Vignettes:** Automatically applies a smooth radial vignette fade (configurable power) to procedural textures so they blend seamlessly into the sculpt mesh surface without harsh box edges.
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
> Python module names cannot contain hyphens (`-`). Because the workspace directory is named `brush-maker`, VS Code's Blender Development extension creates a symlink named `brush-maker` on disk. Blender's extension loader skips this folder with the warning: `is not a supported module name, skipping`.
> 
> **To resolve this, you must rename your project folder on disk to use an underscore:**
> 1. Close VS Code.
> 2. Rename the directory from `/path/to/brush_maker` to `/path/to/brush_maker`.
> 3. Open the renamed folder `/path/to/brush_maker` in VS Code.
> 4. Start the Blender Development link. It will now load successfully.

### 1. Linking Directory to Blender
To avoid constantly re-zipping the extension during development, you can register the development folder directly as a local repository:
1. Open Blender 5.0+.
2. Go to **Edit > Preferences > System**.
3. Under the **File Paths** section, find **Asset Libraries**.
4. In the **Extensions** section of preferences, click the gear icon and add a **Local Repository pointing directly to your local development folder (e.g. `/path/to/brush_maker`).
5. You can now enable and reload the extension on-the-fly.

### 2. File Structure
*   [blender_manifest.toml](file:///path/to/brush_maker/blender_manifest.toml): Manifest file containing extension metadata, minimum Blender version, license, and required permissions (`files`).
*   [__init__.py](file:///path/to/brush_maker/__init__.py): Entry point for registration and submodule reloading.
*   [properties.py](file:///path/to/brush_maker/properties.py): Handles property registrations (dynamic asset libraries search, settings inputs, file list collection).
*   [operators.py](file:///path/to/brush_maker/operators.py): Implements scanning directories, batch importing images, applying brush configurations, and marking/saving assets.
*   [ui.py](file:///path/to/brush_maker/ui.py): Custom UIList draw methods and 3D Viewport sidebar panel layout.

### 3. Packaging Command
To package your extension for release, run Blender in command-line mode:
```bash
blender --command extension build --source /path/to/brush_maker
```
This generates a `.zip` file named `brush_maker-1.0.0.zip` ready for distribution.

---

## How to Use

1. Enter **Sculpt Mode** in the 3D Viewport.
2. Open the Sidebar by pressing **`N`** on your keyboard.
3. Click on the **Brush Maker** tab.
4. Select one of the two tabs at the top of the panel:

### Tab 1: Import Files
1. Set the path to your **Alphas Folder** containing your texture images.
2. Click **Scan Folder**. The panel will populate with the list of detected images.
3. Check/uncheck the boxes next to the textures you want to import. Use **All**, **None**, or **Invert** for batch selection.
4. Configure the **Brush Template & Settings** (Prefix, Base type, Stroke method, Mapping, Tablet pressure toggles, Asset Browser catalog and library target).
5. Click **Generate Brushes** to batch create them.

### Tab 2: Procedural Generator
1. Ensure you have an **Output Directory** selected (the folder where the generated PNG will be written).
2. Set the **Alpha Name** (e.g. `My_Rock_Noise`).
3. Choose a **Pattern Type** (Noise, Voronoi, Turbulence, Stripes, or Radial Gradient) and **Resolution**.
4. Adjust pattern parameters: **Scale / Freq**, layered **Detail/Octaves** (for turbulence), **Contrast**, **Brightness**, and **Inversion**.
5. Enable **Radial Edge Fade** (recommended) and adjust the **Fade Power** exponent to control how wide the center of the brush stamp is.
6. Configure the target **Brush Settings** below.
7. Click **Generate Procedural Brush**. The texture PNG is created and saved, the scanned file list updates, and the brush is registered and configured instantly as a new asset!

