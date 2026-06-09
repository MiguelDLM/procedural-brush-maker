import bpy
import bpy.utils.previews
import os
import re
import math
import mathutils
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree

_preview_collections = {}


def _generate_proc_pixels(res, pattern, scale, detail, contrast, brightness, invert, use_fade, fade_power):
    pixels = [0.0] * (res * res * 4)
    half_res = res / 2.0
    for y in range(res):
        for x in range(res):
            nx = (x - half_res) / half_res
            ny = (y - half_res) / half_res
            dist = math.sqrt(nx * nx + ny * ny)
            coord_x = nx * scale
            coord_y = ny * scale
            pos_vec = Vector((coord_x, coord_y, 0.0))
            val = 0.5
            if pattern == 'NOISE':
                val = (noise.noise(pos_vec) + 1.0) / 2.0
            elif pattern == 'VORONOI':
                try:
                    distances, _ = noise.voronoi(pos_vec)
                    val = min(max(distances[0], 0.0), 1.0)
                except Exception:
                    val = 0.0
            elif pattern == 'TURBULENCE':
                val = noise.turbulence(pos_vec, detail, False)
            elif pattern == 'STRIPES':
                val_x = (math.sin(coord_x * 2.0) + 1.0) / 2.0
                val_y = (math.sin(coord_y * 2.0) + 1.0) / 2.0
                val = (val_x + val_y) / 2.0
            elif pattern == 'GRADIENT':
                val = 1.0 - min(dist, 1.0)
            elif pattern == 'CRACKS':
                try:
                    distances, _ = noise.voronoi(pos_vec)
                    edge = distances[1] - distances[0]
                    crack_w = max(0.02, 0.2 / max(contrast, 0.1))
                    val = min(edge / crack_w, 1.0)
                except Exception:
                    val = 0.5
            elif pattern == 'SCALES':
                row = math.floor(ny * scale)
                stagger = 0.5 if row % 2 else 0.0
                col = math.floor(nx * scale - stagger)
                cx = (col + 0.5 + stagger) / scale
                cy = (row + 0.5) / scale
                # Per-scale height variation via deterministic noise
                h_seed = Vector((col * 0.371 + row * 0.519, col * 0.241 + row * 0.683, 0.0))
                height_var = (noise.noise(h_seed) + 1.0) * 0.5
                dx = (nx - cx) * scale
                dy = (ny - cy) * scale * 1.3
                d_sc = math.sqrt(dx * dx + dy * dy)
                t = max(0.0, 1.0 - d_sc * 1.4)
                t = t * t * (3.0 - 2.0 * t)
                val = t * (0.45 + height_var * 0.55)
            elif pattern == 'HAIR':
                # Two interleaved frequencies + per-strand amplitude variation
                p1 = noise.noise(Vector((coord_y * 0.3, 0.0, 0.11))) * detail * 0.13
                p2 = noise.noise(Vector((coord_y * 0.3, 0.0, 0.87))) * detail * 0.09
                amp = (noise.noise(Vector((nx * scale * 0.7, coord_y * 0.05, 0.4))) + 1.0) / 2.0
                s1 = (math.sin((nx + p1) * scale * math.pi * 2) + 1.0) / 2.0
                s2 = (math.sin((nx + p2) * scale * 1.13 * math.pi * 2) + 1.0) / 2.0
                val = max(s1, s2) * (0.4 + amp * 0.6)
                val = math.pow(max(val, 0.0), 2.2 + detail * 0.15)
            elif pattern == 'PORES':
                try:
                    distances, _ = noise.voronoi(pos_vec)
                    t = max(0.0, 1.0 - distances[0] * 2.2)
                    val = t * t
                except Exception:
                    val = 0.5
            elif pattern == 'BRICKS':
                mortar = max(0.02, detail * 0.012)
                aspect = 2.2
                gy = ny * scale
                brow = math.floor(gy)
                bstagger = 0.5 if brow % 2 else 0.0  # half-brick offset in gx space
                gx = nx * scale * aspect - bstagger
                bcol = math.floor(gx)
                lx = gx - bcol
                ly = gy - brow
                if lx < mortar or lx > 1.0 - mortar or ly < mortar or ly > 1.0 - mortar:
                    val = 0.0
                else:
                    seed_v = Vector((bcol * 0.271 + brow * 0.419, bcol * 0.193 + brow * 0.673, 0.0))
                    val = 0.72 + (noise.noise(seed_v) + 1.0) * 0.14
            elif pattern == 'BUMPS':
                try:
                    distances, _ = noise.voronoi(pos_vec)
                    t = max(0.0, 1.0 - distances[0] * 2.0)
                    val = t * t * (3.0 - 2.0 * t)
                except Exception:
                    val = 0.5
            elif pattern == 'WAVES':
                val = (math.sin(dist * scale * math.pi * 2) + 1.0) / 2.0
                val = math.pow(max(val, 0.0), 1.0 + detail * 0.25)
            elif pattern == 'SCRATCHES':
                n = max(1, detail)
                spread = min(1.2, n * 0.28)
                val = 0.0
                for i in range(n):
                    cx_s = ((i / max(n - 1, 1)) - 0.5) * spread * 2.0 if n > 1 else 0.0
                    si = float(i) * 0.631
                    bend = noise.noise(Vector((ny * 0.85, si, 0.0))) * 0.10
                    w_var = 0.8 + noise.noise(Vector((ny * 2.2, si + 0.5, 0.0))) * 0.35
                    dx = abs(nx - cx_s - bend) * scale * 3.0 / w_var
                    line_val = max(0.0, 1.0 - dx)
                    val = max(val, line_val)
                val = val * val
            val = (val - 0.5) * contrast + 0.5 + brightness
            val = min(max(val, 0.0), 1.0)
            if invert:
                val = 1.0 - val
            alpha_val = 1.0
            if use_fade:
                fade = 0.0 if dist >= 1.0 else max(0.0, 1.0 - math.pow(dist, fade_power))
                val *= fade
                alpha_val = fade
            idx = (y * res + x) * 4
            pixels[idx] = val
            pixels[idx + 1] = val
            pixels[idx + 2] = val
            pixels[idx + 3] = alpha_val
    return pixels


def _save_image_and_make_brush(context, img, file_name, filepath):
    """Save an image datablock to disk then scan + generate a brush from it.

    Returns (ok, message). Temporarily isolates the new file in the scan list so
    only that one alpha becomes a brush, then restores the previous selection.
    """
    try:
        img.filepath_raw = filepath
        img.file_format = 'PNG'
        img.save()
    except Exception as save_err:
        return False, f"Failed to save image file: {save_err}"

    bpy.ops.brushmaker.scan_directory()

    files_list = context.scene.brush_maker_files
    for item in files_list:
        item.selected = (item.name == file_name)

    bpy.ops.brushmaker.generate_brushes()

    for item in files_list:
        item.selected = True

    return True, f"Alpha saved to: {file_name}"


class BRUSHMAKER_OT_scan_directory(bpy.types.Operator):
    """Scan the configured directory for compatible alpha textures"""
    bl_idname = "brushmaker.scan_directory"
    bl_label = "Scan Folder"
    bl_description = "Scan the directory for compatible alpha image files"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        settings = context.scene.brush_maker_settings
        return settings and settings.directory_path

    def execute(self, context):
        settings = context.scene.brush_maker_settings
        directory = bpy.path.abspath(settings.directory_path)

        if not os.path.isdir(directory):
            self.report({'ERROR'}, f"Directory does not exist: {directory}")
            return {'CANCELLED'}

        # Clear existing list
        context.scene.brush_maker_files.clear()

        # Supported image extensions
        valid_exts = {'.png', '.jpg', '.jpeg', '.tga', '.tiff', '.tif', '.exr', '.psd', '.bmp'}
        
        # Scan and sort files
        try:
            files = []
            for f in os.listdir(directory):
                ext = os.path.splitext(f)[1].lower()
                if ext in valid_exts:
                    files.append(f)
            
            files.sort()
            
            for file_name in files:
                item = context.scene.brush_maker_files.add()
                # Store full file path and nice display name
                item.name = file_name
                item.filepath = os.path.join(directory, file_name)
                item.selected = True

            self.report({'INFO'}, f"Scan complete. Found {len(files)} alpha texture files.")
            return {'FINISHED'}

        except Exception as e:
            self.report({'ERROR'}, f"Failed to scan directory: {str(e)}")
            return {'CANCELLED'}


class BRUSHMAKER_OT_generate_brushes(bpy.types.Operator):
    """Generate brushes from selected files in the scanned list"""
    bl_idname = "brushmaker.generate_brushes"
    bl_label = "Generate Brushes"
    bl_description = "Batch generate sculpt brushes from selected alpha files"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return len(context.scene.brush_maker_files) > 0 and any(item.selected for item in context.scene.brush_maker_files)

    def execute(self, context):
        settings = context.scene.brush_maker_settings
        files_list = context.scene.brush_maker_files
        
        selected_items = [item for item in files_list if item.selected]
        if not selected_items:
            self.report({'WARNING'}, "No alpha files selected.")
            return {'CANCELLED'}

        created_count = 0
        skipped_count = 0

        # Retrieve settings
        brush_type = settings.brush_type
        stroke_method = settings.stroke_method
        map_mode = settings.map_mode
        spacing = settings.spacing
        strength = settings.strength
        use_strength_pressure = settings.use_strength_pressure
        size = settings.size
        use_size_pressure = settings.use_size_pressure
        falloff_preset = settings.falloff_preset
        mark_as_asset = settings.mark_as_asset
        asset_library = settings.asset_library
        asset_catalog = settings.asset_catalog.strip()

        for item in selected_items:
            filepath = bpy.path.abspath(item.filepath)
            if not os.path.exists(filepath):
                self.report({'WARNING'}, f"File not found, skipping: {item.name}")
                skipped_count += 1
                continue

            # Determine Brush Name
            if settings.use_filename_as_name:
                base_name = os.path.splitext(item.name)[0]
                # Clean up name (replace underscores/dashes with spaces, capitalize)
                clean_name = base_name.replace('_', ' ').replace('-', ' ').title()
                # Remove extra spaces
                clean_name = re.sub(r'\s+', ' ', clean_name).strip()
            else:
                clean_name = "Alpha"

            brush_name = f"{settings.brush_prefix}{clean_name}"

            # --- Core creation (abort item on failure) ---
            try:
                img = bpy.data.images.load(filepath, check_existing=True)

                tex_name = f"Tex_{brush_name}"
                texture = bpy.data.textures.get(tex_name)
                if not texture:
                    texture = bpy.data.textures.new(name=tex_name, type='IMAGE')
                texture.image = img
                texture.use_alpha = True

                brush = bpy.data.brushes.get(brush_name)
                if not brush:
                    brush = bpy.data.brushes.new(name=brush_name, mode='SCULPT')
            except Exception as e:
                self.report({'ERROR'}, f"Failed to create brush '{brush_name}': {e}")
                skipped_count += 1
                continue

            # --- Configuration (each setting fails independently) ---
            if hasattr(brush, "sculpt_brush_type"):
                try:
                    brush.sculpt_brush_type = brush_type
                except Exception as e:
                    print(f"BrushMaker: sculpt_brush_type failed: {e}")
            elif hasattr(brush, "sculpt_tool"):
                try:
                    brush.sculpt_tool = brush_type
                except Exception as e:
                    print(f"BrushMaker: sculpt_tool failed: {e}")

            try:
                brush.texture = texture
            except Exception as e:
                print(f"BrushMaker: brush.texture failed: {e}")

            try:
                slot = brush.texture_slot
                if slot is not None:
                    slot.map_mode = map_mode
            except Exception as e:
                print(f"BrushMaker: texture_slot.map_mode failed: {e}")

            for attr, val in [
                ('stroke_method', stroke_method),
                ('spacing', spacing),
                ('strength', strength),
                ('size', size),
                ('curve_preset', falloff_preset),
                ('use_strength_pressure', use_strength_pressure),
                ('use_size_pressure', use_size_pressure),
            ]:
                if hasattr(brush, attr):
                    try:
                        setattr(brush, attr, val)
                    except Exception as e:
                        print(f"BrushMaker: brush.{attr} failed: {e}")

            # 4. Handle Assets and Libraries (Blender 4.3/5.0+)
            if mark_as_asset:
                if not brush.asset_data:
                    brush.asset_mark()

                # Try to assign custom preview thumbnail from the alpha texture path
                try:
                    with context.temp_override(id=brush):
                        bpy.ops.ed.lib_id_load_custom_preview(filepath=filepath)
                except Exception as preview_err:
                    print(f"Could not load custom thumbnail for {brush_name}: {preview_err}")

                # If user chose an external asset library, save it there
                if asset_library != 'LOCAL':
                    try:
                        # Save to asset library using Blender 4.3+ operator
                        # First, set this brush as active so the operator can target it
                        context.tool_settings.sculpt.brush = brush

                        bpy.ops.brush.asset_save_as(
                            name=brush.name,
                            asset_library_reference=asset_library,
                            catalog_path=asset_catalog if asset_catalog else "Brushes"
                        )
                    except Exception as save_err:
                        self.report({'WARNING'}, f"Failed to save brush '{brush_name}' to library '{asset_library}': {str(save_err)}. Kept as local asset.")

            created_count += 1

        self.report({'INFO'}, f"Successfully created {created_count} brushes. (Skipped: {skipped_count})")
        return {'FINISHED'}


class BRUSHMAKER_OT_select_all(bpy.types.Operator):
    """Select all files in the scanned list"""
    bl_idname = "brushmaker.select_all"
    bl_label = "Select All"
    bl_description = "Select all scanned files"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        for item in context.scene.brush_maker_files:
            item.selected = True
        return {'FINISHED'}


class BRUSHMAKER_OT_select_none(bpy.types.Operator):
    """Deselect all files in the scanned list"""
    bl_idname = "brushmaker.select_none"
    bl_label = "Select None"
    bl_description = "Deselect all scanned files"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        for item in context.scene.brush_maker_files:
            item.selected = False
        return {'FINISHED'}


class BRUSHMAKER_OT_invert_selection(bpy.types.Operator):
    """Invert selection of all files in the scanned list"""
    bl_idname = "brushmaker.invert_selection"
    bl_label = "Invert Selection"
    bl_description = "Invert the selection of scanned files"
    bl_options = {'INTERNAL'}

    def execute(self, context):
        for item in context.scene.brush_maker_files:
            item.selected = not item.selected
        return {'FINISHED'}

class BRUSHMAKER_OT_generate_procedural_alpha(bpy.types.Operator):
    """Generate a procedural alpha texture and create a sculpt brush from it"""
    bl_idname = "brushmaker.generate_procedural_alpha"
    bl_label = "Generate Procedural Alpha"
    bl_description = "Generate a procedural texture using mathematical noise and save as an alpha brush"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        settings = context.scene.brush_maker_settings
        return settings and settings.directory_path

    def execute(self, context):
        settings = context.scene.brush_maker_settings
        directory = bpy.path.abspath(settings.directory_path)

        if not os.path.isdir(directory):
            self.report({'ERROR'}, f"Directory does not exist: {directory}")
            return {'CANCELLED'}

        res = int(settings.proc_image_resolution)
        pattern = settings.proc_pattern_type
        scale = settings.proc_scale
        detail = settings.proc_detail
        contrast = settings.proc_contrast
        brightness = settings.proc_brightness
        invert = settings.proc_invert
        use_fade = settings.proc_use_radial_fade
        fade_power = settings.proc_radial_fade_power

        alpha_name = settings.proc_alpha_name.strip()
        if not alpha_name:
            alpha_name = "Procedural_Alpha"
        
        file_name = f"{alpha_name}.png"
        filepath = os.path.join(directory, file_name)

        img_name = f"BM_Proc_{alpha_name}"
        img = bpy.data.images.get(img_name)
        if img:
            bpy.data.images.remove(img)
        
        img = bpy.data.images.new(img_name, width=res, height=res, alpha=True)

        img.pixels = _generate_proc_pixels(res, pattern, scale, detail, contrast, brightness, invert, use_fade, fade_power)

        ok, msg = _save_image_and_make_brush(context, img, file_name, filepath)
        if not ok:
            self.report({'ERROR'}, msg)
            return {'CANCELLED'}

        self.report({'INFO'}, f"Procedural {msg}")
        return {'FINISHED'}


class BRUSHMAKER_OT_preview_procedural(bpy.types.Operator):
    """Generate a quick 128px preview of the current procedural pattern"""
    bl_idname = "brushmaker.preview_procedural"
    bl_label = "Preview Procedural"
    bl_description = "Generate a fast 128×128 preview of the current pattern settings"
    bl_options = {'REGISTER', 'INTERNAL'}

    @classmethod
    def poll(cls, context):
        return context.scene.brush_maker_settings is not None

    def execute(self, context):
        s = context.scene.brush_maker_settings
        pixels = _generate_proc_pixels(
            128,
            s.proc_pattern_type,
            s.proc_scale,
            s.proc_detail,
            s.proc_contrast,
            s.proc_brightness,
            s.proc_invert,
            s.proc_use_radial_fade,
            s.proc_radial_fade_power,
        )

        pcoll = _preview_collections.get("proc")
        if pcoll is not None:
            if "preview" not in pcoll:
                thumb = pcoll.new("preview")
            else:
                thumb = pcoll["preview"]
            thumb.image_size = (128, 128)
            thumb.image_pixels_float[:] = pixels

        return {'FINISHED'}


def _resolve_region_faces(obj, source):
    """Return (polygon_index_list, message).

    'SELECTION' uses Edit-Mode face selection; 'VISIBLE' uses the currently
    visible faces (Sculpt-Mode Face Set isolation hides the rest). An empty
    list signals an error described by the message.
    """
    mesh = obj.data
    if source == 'SELECTION':
        idxs = [p.index for p in mesh.polygons if p.select]
        if not idxs:
            return [], "No faces selected. Select faces in Edit Mode, or use the Visible source."
        return idxs, "ok"

    # VISIBLE
    visible = [p.index for p in mesh.polygons if not p.hide]
    if not visible:
        return [], "All faces are hidden — nothing to capture."
    if len(visible) == len(mesh.polygons):
        return visible, "whole"  # nothing isolated: capturing the whole object
    return visible, "ok"


_SQRT2 = math.sqrt(2.0)


def _compute_edge_feather(heights, res, feather_px):
    """Per-pixel feather factor (0..1) that ramps inward from the captured
    silhouette edge, so the stamp blends out instead of ending in a hard line.

    Uses a two-pass chamfer distance transform: background pixels (no surface
    hit) are distance 0; hit pixels store their distance to the nearest
    background pixel. The distance is mapped through smoothstep over feather_px.
    """
    n = res * res
    INF = float('inf')
    dist = [0.0 if heights[i] is None else INF for i in range(n)]

    # Forward pass: top-left -> bottom-right
    for y in range(res):
        ybase = y * res
        for x in range(res):
            i = ybase + x
            d = dist[i]
            if d == 0.0:
                continue
            if x > 0 and dist[i - 1] + 1.0 < d:
                d = dist[i - 1] + 1.0
            if y > 0:
                if dist[i - res] + 1.0 < d:
                    d = dist[i - res] + 1.0
                if x > 0 and dist[i - res - 1] + _SQRT2 < d:
                    d = dist[i - res - 1] + _SQRT2
                if x < res - 1 and dist[i - res + 1] + _SQRT2 < d:
                    d = dist[i - res + 1] + _SQRT2
            dist[i] = d

    # Backward pass: bottom-right -> top-left
    for y in range(res - 1, -1, -1):
        ybase = y * res
        for x in range(res - 1, -1, -1):
            i = ybase + x
            d = dist[i]
            if d == 0.0:
                continue
            if x < res - 1 and dist[i + 1] + 1.0 < d:
                d = dist[i + 1] + 1.0
            if y < res - 1:
                if dist[i + res] + 1.0 < d:
                    d = dist[i + res] + 1.0
                if x < res - 1 and dist[i + res + 1] + _SQRT2 < d:
                    d = dist[i + res + 1] + _SQRT2
                if x > 0 and dist[i + res - 1] + _SQRT2 < d:
                    d = dist[i + res - 1] + _SQRT2
            dist[i] = d

    inv = 1.0 / feather_px
    feather = [0.0] * n
    for i in range(n):
        d = dist[i]
        if d <= 0.0:
            continue
        if d >= feather_px:
            feather[i] = 1.0
        else:
            t = d * inv
            feather[i] = t * t * (3.0 - 2.0 * t)  # smoothstep
    return feather


class BRUSHMAKER_OT_capture_stamp(bpy.types.Operator):
    """Bake a heightmap alpha from a mesh surface region (Face Set or selection)"""
    bl_idname = "brushmaker.capture_stamp"
    bl_label = "Capture Stamp from Surface"
    bl_description = ("Raycast a mesh surface region to bake a heightmap alpha and "
                      "create a sculpt brush from it. Runs in the background so the "
                      "UI stays responsive (press ESC to cancel)")
    bl_options = {'REGISTER', 'UNDO'}

    _timer = None

    @classmethod
    def poll(cls, context):
        settings = context.scene.brush_maker_settings
        obj = context.active_object
        return bool(settings and settings.directory_path
                    and obj and obj.type == 'MESH')

    # ---- Setup: build the BVH + projection basis, allocate the height buffer ----
    def _setup(self, context):
        settings = context.scene.brush_maker_settings
        directory = bpy.path.abspath(settings.directory_path)
        if not os.path.isdir(directory):
            return False, f"Directory does not exist: {directory}"

        obj = context.active_object
        # Flush live Edit-Mode selection/geometry so flags are current
        if obj.mode == 'EDIT':
            obj.update_from_editmode()
        mesh = obj.data

        face_idxs, rmsg = _resolve_region_faces(obj, settings.stamp_region_source)
        if not face_idxs:
            return False, rmsg

        mw = obj.matrix_world
        normal_mat = mw.to_3x3().inverted().transposed()

        # Build a compact world-space copy of just the region (cheap for large scans)
        vmap = {}
        verts = []
        polys = []
        avg_n = Vector((0.0, 0.0, 0.0))  # area-weighted region normal
        for i in face_idxs:
            p = mesh.polygons[i]
            avg_n += (normal_mat @ p.normal) * p.area
            local = []
            for vid in p.vertices:
                ci = vmap.get(vid)
                if ci is None:
                    ci = len(verts)
                    vmap[vid] = ci
                    verts.append(mw @ mesh.vertices[vid].co)
                local.append(ci)
            polys.append(tuple(local))

        if not verts:
            return False, "Region has no geometry to capture."

        if avg_n.length < 1e-6:
            avg_n = Vector((0.0, 0.0, 1.0))
        region_n = avg_n.normalized()

        # Projection basis (N = axis the grid looks down; rays travel along -N)
        rv3d = getattr(context, "region_data", None)
        if settings.stamp_projection == 'VIEW' and rv3d is not None:
            view_rot = rv3d.view_rotation
            N = (view_rot @ Vector((0.0, 0.0, 1.0))).normalized()  # toward viewer
            T = (view_rot @ Vector((1.0, 0.0, 0.0))).normalized()  # screen right
            B = (view_rot @ Vector((0.0, 1.0, 0.0))).normalized()  # screen up
        else:
            N = region_n
            ref = Vector((0.0, 0.0, 1.0)) if abs(N.z) < 0.9 else Vector((1.0, 0.0, 0.0))
            T = ref.cross(N).normalized()
            B = N.cross(T).normalized()

        center = sum(verts, Vector((0.0, 0.0, 0.0))) / len(verts)

        us = [(p - center).dot(T) for p in verts]
        vs = [(p - center).dot(B) for p in verts]
        hs = [(p - center).dot(N) for p in verts]
        half = max(max(us) - min(us), max(vs) - min(vs)) * 0.5 * max(settings.stamp_padding, 1.0)
        if half < 1e-6:
            return False, "Region is too small to capture."

        min_h, max_h = min(hs), max(hs)
        extent_h = max_h - min_h
        margin = max(half, extent_h, 1e-4) * 0.5 + 1e-4
        origin_h = max_h + margin

        try:
            bvh = BVHTree.FromPolygons(verts, polys, all_triangles=False, epsilon=0.0)
        except Exception as e:
            return False, f"Failed to build BVH tree: {e}"

        res = int(settings.stamp_resolution)
        self._settings = settings
        self._directory = directory
        self._res = res
        self._bvh = bvh
        self._N, self._T, self._B = N, T, B
        self._center = center
        self._origin_h = origin_h
        self._ray_dist = (origin_h - min_h) + margin
        self._half = half
        self._heights = [None] * (res * res)
        self._hit_min = float('inf')
        self._hit_max = float('-inf')
        self._hit_count = 0
        self._row = 0
        # Cast roughly this many rays per timer tick to stay responsive
        self._batch_rows = max(1, 6000 // res)
        self._whole = (rmsg == "whole")
        return True, "ok"

    # ---- Cast one band of rows of the sample grid ----
    def _process_rows(self, n_rows):
        res = self._res
        bvh = self._bvh
        N, T, B = self._N, self._T, self._B
        center, origin_h, ray_dist, half = self._center, self._origin_h, self._ray_dist, self._half
        neg_N = -N
        heights = self._heights
        hit_min, hit_max = self._hit_min, self._hit_max
        hits = self._hit_count

        end = min(self._row + n_rows, res)
        for y in range(self._row, end):
            v = ((y + 0.5) / res * 2.0 - 1.0) * half
            row_base = center + B * v + N * origin_h
            base = y * res
            for x in range(res):
                u = ((x + 0.5) / res * 2.0 - 1.0) * half
                loc, _, _, _ = bvh.ray_cast(row_base + T * u, neg_N, ray_dist)
                if loc is None:
                    continue
                h = (loc - center).dot(N)
                heights[base + x] = h
                hits += 1
                if h < hit_min:
                    hit_min = h
                if h > hit_max:
                    hit_max = h
        self._row = end
        self._hit_min, self._hit_max = hit_min, hit_max
        self._hit_count = hits

    # ---- Convert the height buffer into an image + brush ----
    def _build_and_save(self, context):
        s = self._settings
        res = self._res
        contrast, brightness = s.stamp_contrast, s.stamp_brightness
        invert = s.stamp_invert
        use_fade, fade_power = s.stamp_use_radial_fade, s.stamp_radial_fade_power
        heights = self._heights
        hit_min = self._hit_min
        h_range = self._hit_max - self._hit_min

        # Soften the captured silhouette edge so it blends instead of cutting off
        feather = None
        if s.stamp_edge_smooth > 0.0:
            feather_px = max(1.0, s.stamp_edge_smooth * res * 0.25)
            feather = _compute_edge_feather(heights, res, feather_px)

        pixels = [0.0] * (res * res * 4)
        for y in range(res):
            ny = (y + 0.5) / res * 2.0 - 1.0
            for x in range(res):
                idx = y * res + x
                h = heights[idx]
                pidx = idx * 4
                if h is None:
                    continue  # background stays black + transparent
                val = (h - hit_min) / h_range
                val = (val - 0.5) * contrast + 0.5 + brightness
                val = min(max(val, 0.0), 1.0)
                if invert:
                    val = 1.0 - val
                mult = 1.0
                if use_fade:
                    nx = (x + 0.5) / res * 2.0 - 1.0
                    dist = math.sqrt(nx * nx + ny * ny)
                    mult *= 0.0 if dist >= 1.0 else max(0.0, 1.0 - math.pow(dist, fade_power))
                if feather is not None:
                    mult *= feather[idx]
                val *= mult
                pixels[pidx] = val
                pixels[pidx + 1] = val
                pixels[pidx + 2] = val
                pixels[pidx + 3] = mult

        alpha_name = s.stamp_alpha_name.strip() or "Stamp_Alpha"
        file_name = f"{alpha_name}.png"
        filepath = os.path.join(self._directory, file_name)

        img_name = f"BM_Stamp_{alpha_name}"
        img = bpy.data.images.get(img_name)
        if img:
            bpy.data.images.remove(img)
        img = bpy.data.images.new(img_name, width=res, height=res, alpha=True)
        img.pixels = pixels

        pcoll = _preview_collections.get("stamp")
        if pcoll is not None:
            thumb = pcoll.get("preview") or pcoll.new("preview")
            thumb.image_size = (res, res)
            thumb.image_pixels_float[:] = pixels

        return _save_image_and_make_brush(context, img, file_name, filepath)

    def _cleanup(self, context):
        wm = context.window_manager
        if self._timer is not None:
            wm.event_timer_remove(self._timer)
            self._timer = None
        try:
            wm.progress_end()
        except Exception:
            pass
        try:
            context.workspace.status_text_set(None)
        except Exception:
            pass

    def _finish(self, context):
        self._cleanup(context)
        if self._hit_max <= self._hit_min:
            self.report({'ERROR'}, "No surface was hit. Check the region faces and their normals.")
            return {'CANCELLED'}

        coverage = self._hit_count / (self._res * self._res) * 100.0
        # Low coverage usually means a grazing projection (a thin streak)
        if coverage < 8.0:
            self.report({'WARNING'},
                        f"Only {coverage:.0f}% of the stamp was hit — the projection is "
                        f"grazing the surface. Switch Projection to 'Current View' and look "
                        f"straight at the detail, then capture again.")
            return {'CANCELLED'}

        ok, fmsg = self._build_and_save(context)
        if not ok:
            self.report({'ERROR'}, fmsg)
            return {'CANCELLED'}
        note = " (whole object — isolate a Face Set for a smaller region)" if self._whole else ""
        self.report({'INFO'}, f"Stamp {fmsg} ({coverage:.0f}% coverage){note}")
        return {'FINISHED'}

    # ---- Entry points ----
    def execute(self, context):
        # Non-interactive path (scripting): run synchronously
        ok, msg = self._setup(context)
        if not ok:
            self.report({'ERROR'}, msg)
            return {'CANCELLED'}
        while self._row < self._res:
            self._process_rows(self._res)
        return self._finish(context)

    def invoke(self, context, event):
        ok, msg = self._setup(context)
        if not ok:
            self.report({'ERROR'}, msg)
            return {'CANCELLED'}
        wm = context.window_manager
        wm.progress_begin(0, self._res)
        self._timer = wm.event_timer_add(0.01, window=context.window)
        wm.modal_handler_add(self)
        context.workspace.status_text_set("Capturing stamp… (ESC to cancel)")
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        if event.type in {'ESC', 'RIGHTMOUSE'}:
            self._cleanup(context)
            self.report({'WARNING'}, "Stamp capture cancelled.")
            return {'CANCELLED'}
        if event.type == 'TIMER':
            self._process_rows(self._batch_rows)
            context.window_manager.progress_update(self._row)
            pct = int(self._row / self._res * 100)
            context.workspace.status_text_set(f"Capturing stamp… {pct}%  (ESC to cancel)")
            if self._row >= self._res:
                return self._finish(context)
        return {'RUNNING_MODAL'}


def register():
    _preview_collections["proc"] = bpy.utils.previews.new()
    _preview_collections["import"] = bpy.utils.previews.new()
    _preview_collections["stamp"] = bpy.utils.previews.new()

    bpy.utils.register_class(BRUSHMAKER_OT_scan_directory)
    bpy.utils.register_class(BRUSHMAKER_OT_generate_brushes)
    bpy.utils.register_class(BRUSHMAKER_OT_select_all)
    bpy.utils.register_class(BRUSHMAKER_OT_select_none)
    bpy.utils.register_class(BRUSHMAKER_OT_invert_selection)
    bpy.utils.register_class(BRUSHMAKER_OT_generate_procedural_alpha)
    bpy.utils.register_class(BRUSHMAKER_OT_preview_procedural)
    bpy.utils.register_class(BRUSHMAKER_OT_capture_stamp)

def unregister():
    bpy.utils.unregister_class(BRUSHMAKER_OT_capture_stamp)
    bpy.utils.unregister_class(BRUSHMAKER_OT_preview_procedural)
    bpy.utils.unregister_class(BRUSHMAKER_OT_generate_procedural_alpha)
    bpy.utils.unregister_class(BRUSHMAKER_OT_invert_selection)
    bpy.utils.unregister_class(BRUSHMAKER_OT_select_none)
    bpy.utils.unregister_class(BRUSHMAKER_OT_select_all)
    bpy.utils.unregister_class(BRUSHMAKER_OT_generate_brushes)
    bpy.utils.unregister_class(BRUSHMAKER_OT_scan_directory)

    for pcoll in _preview_collections.values():
        bpy.utils.previews.remove(pcoll)
    _preview_collections.clear()
