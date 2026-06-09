import bpy


def _proc_preview_update(self, context):
    try:
        bpy.ops.brushmaker.preview_procedural('EXEC_DEFAULT')
    except Exception:
        pass


def get_asset_libraries(self, context):
    """Dynamic callback to fetch all available asset libraries from Blender Preferences."""
    items = [
        ('LOCAL', "Current File (Local)", "Create and mark brushes as assets in the active blend file")
    ]
    try:
        for lib in context.preferences.filepaths.asset_libraries:
            if lib.name:
                items.append((lib.name, lib.name, f"Save and mark brushes in asset library: {lib.name}"))
    except AttributeError:
        # Fallback if structure changes or files are accessed outside standard UI thread
        pass
    return items

class BrushMakerFileItem(bpy.types.PropertyGroup):
    """Represents a single texture file in the scan results."""
    name: bpy.props.StringProperty(
        name="Name",
        description="Texture file name"
    )
    filepath: bpy.props.StringProperty(
        name="File Path",
        description="Full path to the texture file"
    )
    selected: bpy.props.BoolProperty(
        name="Import",
        default=True,
        description="Toggle whether to generate a brush from this texture"
    )

class BrushMakerSettings(bpy.types.PropertyGroup):
    """Configuration settings for scanning and brush generation."""
    
    # Directory Scan Settings
    directory_path: bpy.props.StringProperty(
        name="Alphas Directory",
        subtype='DIR_PATH',
        description="Folder containing alpha texture images (PNG, JPG, TIFF, PSD, EXR)"
    )
    
    # Brushes Naming Configuration
    use_filename_as_name: bpy.props.BoolProperty(
        name="Use Filename",
        default=True,
        description="Use the alpha filename (without extension) as the brush name"
    )
    
    brush_prefix: bpy.props.StringProperty(
        name="Brush Prefix",
        default="BM_",
        description="Prefix prepended to each new brush name"
    )
    
    # Base Brush Setup
    brush_type: bpy.props.EnumProperty(
        name="Base Brush Type",
        items=[
            ('DRAW', "Draw", "Standard sculpting draw brush"),
            ('DRAW_SHARP', "Draw Sharp", "Sharp draw brush"),
            ('CLAY', "Clay", "Clay brush"),
            ('CLAY_STRIPS', "Clay Strips", "Clay strips brush"),
            ('CREASE', "Crease", "Crease brush"),
            ('FLATTEN', "Flatten", "Flatten brush"),
            ('FILL', "Fill", "Fill brush"),
            ('SCRAPE', "Scrape", "Scrape brush"),
            ('GRAB', "Grab", "Grab brush"),
            ('MASK', "Mask", "Mask brush"),
        ],
        default='DRAW',
        description="Base sculpting tool template to use for the new brushes"
    )
    
    # Stroke Settings
    stroke_method: bpy.props.EnumProperty(
        name="Stroke Method",
        items=[
            ('SPACE', "Space", "Apply stroke as a series of dots along the mouse path"),
            ('DRAG_DOT', "Drag Dot", "Drag a single instance of the brush texture across the surface"),
            ('ANCHORED', "Anchored", "Click and drag to scale/rotate a single instance of the texture"),
            ('DOTS', "Dots", "Apply stroke as simple mouse-speed-dependent dots"),
            ('LINE', "Line", "Draw a straight line of paint"),
        ],
        default='ANCHORED',
        description="Stroke method for the brush"
    )
    
    spacing: bpy.props.IntProperty(
        name="Spacing (%)",
        default=10,
        min=1,
        max=500,
        description="Spacing between brush dabs in percentage of brush size (for Space stroke method)"
    )
    
    # Strength settings
    strength: bpy.props.FloatProperty(
        name="Strength",
        default=0.5,
        min=0.0,
        max=1.0,
        description="Default strength for the generated brushes"
    )
    
    use_strength_pressure: bpy.props.BoolProperty(
        name="Pressure Strength",
        default=True,
        description="Enable pen pressure sensitivity for brush strength"
    )
    
    # Size settings
    size: bpy.props.IntProperty(
        name="Radius (px)",
        default=50,
        min=1,
        max=1000,
        description="Default radius in pixels for the generated brushes"
    )
    
    use_size_pressure: bpy.props.BoolProperty(
        name="Pressure Radius",
        default=False,
        description="Enable pen pressure sensitivity for brush radius"
    )
    
    # Texture Settings
    map_mode: bpy.props.EnumProperty(
        name="Texture Mapping",
        items=[
            ('AREA_PLANE', "Area Plane", "Project texture along local surface normal (ideal for alphas)"),
            ('VIEW_PLANE', "View Plane", "Project texture along the current view direction"),
            ('STENCIL', "Stencil", "Display texture as screen-space overlay to paint/sculpt through"),
            ('TILED', "Tiled", "Tile texture across the viewport"),
        ],
        default='AREA_PLANE',
        description="How the texture is mapped onto the mesh surface"
    )
    
    # Falloff Settings
    falloff_preset: bpy.props.EnumProperty(
        name="Falloff Curve",
        items=[
            ('SMOOTH', "Smooth", "Smooth falloff"),
            ('SPHERE', "Sphere", "Spherical falloff"),
            ('ROOT', "Root", "Root-shaped falloff"),
            ('SHARP', "Sharp", "Sharp falloff"),
            ('LIN', "Linear", "Linear falloff"),
            ('POW4', "Power 4", "Power of 4 curve"),
            ('MAX', "Constant", "Constant maximum strength across brush"),
        ],
        default='SMOOTH',
        description="Brush curve falloff preset"
    )
    
    # Asset Management Settings
    mark_as_asset: bpy.props.BoolProperty(
        name="Mark as Asset",
        default=True,
        description="Automatically mark generated brushes as assets"
    )
    
    asset_library: bpy.props.EnumProperty(
        name="Target Library",
        items=get_asset_libraries,
        description="Select the asset library where brushes should be registered"
    )
    
    asset_catalog: bpy.props.StringProperty(
        name="Catalog Path",
        default="Brushes",
        description="Catalog path in the Asset Browser (e.g. Brushes/Alphas)"
    )

    # --- Procedural Alpha Generator Settings ---
    proc_alpha_name: bpy.props.StringProperty(
        name="Alpha Name",
        default="Procedural_Alpha",
        description="Base name for the generated procedural alpha file"
    )

    proc_pattern_type: bpy.props.EnumProperty(
        name="Pattern Type",
        items=[
            ('NOISE',       "Noise (Perlin)",    "Smooth organic Perlin noise — general purpose base"),
            ('TURBULENCE',  "Turbulence",        "Multi-octave fractal noise — rough stone, terrain"),
            ('VORONOI',     "Voronoi (Cells)",   "Voronoi cell interiors — pebbles, cobblestone"),
            ('CRACKS',      "Cracks",            "Voronoi cell edges — cracked mud, stone seams, scales outline"),
            ('BUMPS',       "Bumps / Nodules",   "Smooth round Voronoi bumps — warts, skin nodules, cobblestone"),
            ('PORES',       "Pores / Skin",      "Dense fine Voronoi bumps — skin pores, organic surface"),
            ('SCALES',      "Scales",            "Staggered oval bumps — fish or reptile scales, roof tiles"),
            ('BRICKS',      "Bricks / Tiles",    "Staggered rectangular grid with mortar — bricks, stone tiles"),
            ('HAIR',        "Hair / Fiber",      "Directional wavy stripes — hair, fur, wood grain, fabric"),
            ('WAVES',       "Waves / Rings",     "Concentric sine rings — ripples, tree rings, fingerprints"),
            ('SCRATCHES',   "Scratches / Claws", "N parallel curved lines with width variation — claw marks, cuts"),
            ('STRIPES',     "Diamond / Floor",   "Sine wave in X+Y — diamond tiles, floor patterns, chainmail base"),
            ('GRADIENT',    "Radial Gradient",   "Simple circular radial gradient — smooth rounded stamp"),
        ],
        default='NOISE',
        update=_proc_preview_update,
        description="The mathematical pattern algorithm to use"
    )

    proc_image_resolution: bpy.props.EnumProperty(
        name="Resolution",
        items=[
            ('128', "128 x 128", "Low resolution (very fast)"),
            ('256', "256 x 256", "Medium-low resolution (fast)"),
            ('512', "512 x 512", "Standard brush resolution (balanced)"),
            ('1024', "1024 x 1024", "High resolution (slow generation)"),
        ],
        default='512',
        description="Width and height of the generated texture in pixels"
    )

    proc_scale: bpy.props.FloatProperty(
        name="Scale / Freq",
        default=10.0,
        min=0.1,
        max=100.0,
        update=_proc_preview_update,
        description="Scaling factor / frequency of the generated pattern (smaller makes it larger)"
    )

    proc_detail: bpy.props.IntProperty(
        name="Detail / Octaves",
        default=3,
        min=1,
        max=8,
        update=_proc_preview_update,
        description="Turbulence: octaves — Hair: waviness — Bricks: mortar thickness — Waves: ring sharpness"
    )

    proc_contrast: bpy.props.FloatProperty(
        name="Contrast",
        default=1.0,
        min=0.1,
        max=10.0,
        update=_proc_preview_update,
        description="Contrast multiplier of the pattern"
    )

    proc_brightness: bpy.props.FloatProperty(
        name="Brightness",
        default=0.0,
        min=-1.0,
        max=1.0,
        update=_proc_preview_update,
        description="Offset added to the pattern values"
    )

    proc_invert: bpy.props.BoolProperty(
        name="Invert Pattern",
        default=False,
        update=_proc_preview_update,
        description="Invert black and white values of the pattern"
    )

    proc_use_radial_fade: bpy.props.BoolProperty(
        name="Radial Edge Fade",
        default=True,
        update=_proc_preview_update,
        description="Apply a circular vignette to smoothly fade the alpha out to transparent at the edges"
    )

    proc_radial_fade_power: bpy.props.FloatProperty(
        name="Fade Power",
        default=2.0,
        min=0.5,
        max=10.0,
        update=_proc_preview_update,
        description="Exponent curve of the radial fade. Higher values keep the center wider"
    )

    # --- Surface Stamp (Heightmap Capture) Settings ---
    stamp_region_source: bpy.props.EnumProperty(
        name="Region Source",
        items=[
            ('VISIBLE', "Visible / Face Set", "Capture the currently visible faces. In Sculpt Mode, isolate a Face Set (hover and press H) to capture just that region"),
            ('SELECTION', "Face Selection", "Capture the faces selected in Edit Mode"),
        ],
        default='VISIBLE',
        description="How to choose which faces of the active mesh are captured"
    )

    stamp_projection: bpy.props.EnumProperty(
        name="Projection",
        items=[
            ('VIEW', "Current View", "Project along the current viewport camera direction. Orbit so you look straight at the detail, then capture. Robust — recommended"),
            ('NORMAL', "Average Normal", "Project along the average (area-weighted) normal of the region. Best for a flat, isolated patch; can fail on curved regions or the whole object"),
        ],
        default='VIEW',
        description="Direction from which the surface height is captured"
    )

    stamp_alpha_name: bpy.props.StringProperty(
        name="Alpha Name",
        default="Stamp_Alpha",
        description="Base name for the captured stamp alpha file"
    )

    stamp_resolution: bpy.props.EnumProperty(
        name="Resolution",
        items=[
            ('128', "128 x 128", "Low resolution (very fast capture)"),
            ('256', "256 x 256", "Medium resolution (balanced — recommended)"),
            ('512', "512 x 512", "High resolution (slow — many raycasts)"),
            ('1024', "1024 x 1024", "Very high resolution (very slow)"),
        ],
        default='256',
        description="Sample grid resolution. Each pixel casts one ray, so higher values are much slower"
    )

    stamp_padding: bpy.props.FloatProperty(
        name="Border Padding",
        default=1.1,
        min=1.0,
        max=2.0,
        description="Extra margin around the selection bounds (1.0 = tight, 2.0 = double the area)"
    )

    stamp_contrast: bpy.props.FloatProperty(
        name="Contrast",
        default=1.0,
        min=0.1,
        max=10.0,
        description="Contrast multiplier applied to the captured height values"
    )

    stamp_brightness: bpy.props.FloatProperty(
        name="Brightness",
        default=0.0,
        min=-1.0,
        max=1.0,
        description="Offset added to the captured height values"
    )

    stamp_invert: bpy.props.BoolProperty(
        name="Invert Height",
        default=False,
        description="Invert the heightmap (recesses become raised — useful for carving cracks/pores)"
    )

    stamp_edge_smooth: bpy.props.FloatProperty(
        name="Edge Smoothing",
        default=0.15,
        min=0.0,
        max=1.0,
        subtype='FACTOR',
        description="Feather the captured silhouette edge inward so the stamp blends "
                    "smoothly instead of ending in a hard line (0 = off)"
    )

    stamp_use_radial_fade: bpy.props.BoolProperty(
        name="Radial Edge Fade",
        default=True,
        description="Fade the captured alpha to transparent toward the edges"
    )

    stamp_radial_fade_power: bpy.props.FloatProperty(
        name="Fade Power",
        default=2.0,
        min=0.5,
        max=10.0,
        description="Exponent curve of the radial fade. Higher values keep the center wider"
    )


def register():
    bpy.utils.register_class(BrushMakerFileItem)
    bpy.utils.register_class(BrushMakerSettings)
    bpy.types.Scene.brush_maker_files = bpy.props.CollectionProperty(type=BrushMakerFileItem)
    bpy.types.Scene.brush_maker_files_index = bpy.props.IntProperty(default=0)
    bpy.types.Scene.brush_maker_settings = bpy.props.PointerProperty(type=BrushMakerSettings)
    bpy.types.Scene.brush_maker_tab = bpy.props.EnumProperty(
        name="Tab",
        items=[
            ('IMPORT', "Import", "Import alpha images from a folder"),
            ('PROCEDURAL', "Procedural", "Generate math/noise textures procedurally"),
            ('STAMP', "Stamp", "Bake a heightmap alpha from a selected mesh surface"),
        ],
        default='IMPORT'
    )

def unregister():
    del bpy.types.Scene.brush_maker_tab
    del bpy.types.Scene.brush_maker_settings
    del bpy.types.Scene.brush_maker_files_index
    del bpy.types.Scene.brush_maker_files
    bpy.utils.unregister_class(BrushMakerSettings)
    bpy.utils.unregister_class(BrushMakerFileItem)

