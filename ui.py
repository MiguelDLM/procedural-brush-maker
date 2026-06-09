import bpy
from . import operators as _op

class BRUSHMAKER_UL_file_list(bpy.types.UIList):
    """Custom UI list for displaying scanned alpha files with checkbox toggles."""
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname):
        row = layout.row(align=True)
        chk_icon = 'CHECKBOX_HLT' if item.selected else 'CHECKBOX_DEHLT'
        row.prop(item, "selected", text="", icon=chk_icon, emboss=False)
        row.label(text=item.name)

class BRUSHMAKER_PT_sidebar_panel(bpy.types.Panel):
    """Sidebar panel for the Brush Maker tools in the 3D Viewport."""
    bl_label = "Brush Maker"
    bl_idname = "BRUSHMAKER_PT_sidebar_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Brush Maker'

    @classmethod
    def poll(cls, context):
        # Sculpt for brush usage, Edit Mesh for Stamp face selection
        return context.mode in {'SCULPT', 'EDIT_MESH'}

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        settings = scene.brush_maker_settings
        files = scene.brush_maker_files

        # --- Tab Selection ---
        row = layout.row(align=True)
        row.prop(scene, "brush_maker_tab", expand=True)
        layout.separator()

        if scene.brush_maker_tab == 'IMPORT':
            # --- Directory Configuration ---
            col = layout.column(align=True)
            col.label(text="Alphas Folder:", icon='FOLDER_REDIRECT')
            col.prop(settings, "directory_path", text="")
            col.separator()
            col.operator("brushmaker.scan_directory", text="Scan Folder", icon='FILE_FOLDER')

            layout.separator()

            # --- Scanned Results ---
            if len(files) > 0:
                box = layout.box()
                box.label(text=f"Detected Textures ({len(files)})", icon='TEXTURE_DATA')
                
                # Render files list
                box.template_list(
                    "BRUSHMAKER_UL_file_list", 
                    "", 
                    scene, 
                    "brush_maker_files", 
                    scene, 
                    "brush_maker_files_index",
                    rows=6
                )
                
                # Selection Utilities
                n_sel = sum(1 for f in files if f.selected)
                row = box.row(align=True)
                row.operator("brushmaker.select_all", text="All")
                row.operator("brushmaker.select_none", text="None")
                row.operator("brushmaker.invert_selection", text="Invert")
                row.label(text=f"{n_sel}/{len(files)}")
                
                layout.separator()

                # --- Alpha Preview ---
                idx = scene.brush_maker_files_index
                if 0 <= idx < len(files):
                    sel = files[idx]
                    if sel.filepath:
                        pcoll = _op._preview_collections.get("import")
                        if pcoll is not None:
                            if sel.filepath not in pcoll:
                                try:
                                    pcoll.load(sel.filepath, sel.filepath, 'IMAGE')
                                except Exception:
                                    pass
                            thumb = pcoll.get(sel.filepath)
                            if thumb:
                                box_prev = layout.box()
                                box_prev.label(text=sel.name, icon='IMAGE_DATA')
                                row_img = box_prev.row()
                                row_img.alignment = 'CENTER'
                                row_img.template_icon(icon_value=thumb.icon_id, scale=8.0)

                layout.separator()

                # --- Configuration Panel ---
                box_cfg = layout.box()
                box_cfg.label(text="Brush Template & Settings", icon='TOOL_SETTINGS')
                
                # Naming conventions
                col_naming = box_cfg.column(align=True)
                col_naming.prop(settings, "use_filename_as_name")
                col_naming.prop(settings, "brush_prefix")
                
                box_cfg.separator()
                
                # Properties
                col_props = box_cfg.column(align=True)
                col_props.prop(settings, "brush_type")
                col_props.prop(settings, "stroke_method")
                if settings.stroke_method in {'SPACE', 'DOTS'}:
                    col_props.prop(settings, "spacing")
                    
                col_props.prop(settings, "map_mode")
                col_props.prop(settings, "falloff_preset")
                
                box_cfg.separator()
                
                # Sliders
                col_sliders = box_cfg.column(align=True)
                
                row_strength = col_sliders.row(align=True)
                row_strength.prop(settings, "strength")
                row_strength.prop(settings, "use_strength_pressure", text="", icon='STYLUS_PRESSURE')
                
                row_size = col_sliders.row(align=True)
                row_size.prop(settings, "size")
                row_size.prop(settings, "use_size_pressure", text="", icon='STYLUS_PRESSURE')
                
                box_cfg.separator()
                
                # Asset management
                box_asset = box_cfg.box()
                box_asset.label(text="Asset Browser Settings", icon='ASSET_MANAGER')
                box_asset.prop(settings, "mark_as_asset")
                
                if settings.mark_as_asset:
                    box_asset.prop(settings, "asset_library")
                    if settings.asset_library != 'LOCAL':
                        box_asset.prop(settings, "asset_catalog")
                
                layout.separator()
                
                # --- Execution ---
                row_gen = layout.row()
                row_gen.scale_y = 1.8
                # Only enable if at least one checkbox is selected
                any_selected = any(item.selected for item in files)
                row_gen.enabled = any_selected
                row_gen.operator("brushmaker.generate_brushes", text="Generate Brushes", icon='BRUSH_DATA')
            else:
                # Welcome/Empty State
                box_empty = layout.box()
                col_empty = box_empty.column(align=True)
                col_empty.alignment = 'CENTER'
                col_empty.label(text="Alpha list is empty.", icon='INFO')
                col_empty.label(text="Select a directory and scan")
                col_empty.label(text="to start building brushes.")
        
        elif scene.brush_maker_tab == 'PROCEDURAL':
            # Check for directory path validation
            col = layout.column(align=True)
            col.label(text="Output Directory (Save target):", icon='FOLDER_REDIRECT')
            col.prop(settings, "directory_path", text="")
            if not settings.directory_path:
                col.separator()
                box_warn = col.box()
                box_warn.alert = True
                box_warn.label(text="Please select an Alphas Folder first", icon='ERROR')
                box_warn.label(text="to enable procedural alpha generation.")
                return

            layout.separator()
            
            # Procedural Settings Box
            box_proc = layout.box()
            box_proc.label(text="Procedural Pattern Configuration", icon='MOD_NOISE')
            
            box_proc.prop(settings, "proc_alpha_name")
            box_proc.prop(settings, "proc_pattern_type")
            box_proc.prop(settings, "proc_image_resolution")
            
            box_proc.separator()
            
            # Selective parameters depending on pattern
            col_params = box_proc.column(align=True)
            if settings.proc_pattern_type != 'GRADIENT':
                col_params.prop(settings, "proc_scale")
                
            if settings.proc_pattern_type in {'TURBULENCE', 'HAIR', 'BRICKS', 'WAVES', 'SCRATCHES'}:
                col_params.prop(settings, "proc_detail")
                
            col_params.prop(settings, "proc_contrast")
            col_params.prop(settings, "proc_brightness")
            col_params.prop(settings, "proc_invert")
            
            box_proc.separator()
            
            # Vignette Settings
            box_fade = box_proc.box()
            box_fade.label(text="Radial Vignette (Soft Edges)", icon='SPHERECURVE')
            box_fade.prop(settings, "proc_use_radial_fade")
            if settings.proc_use_radial_fade:
                box_fade.prop(settings, "proc_radial_fade_power")
                
            layout.separator()

            # Live Preview
            box_preview = layout.box()
            row_prev = box_preview.row()
            row_prev.label(text="Live Preview", icon='TEXTURE')
            row_prev.operator("brushmaker.preview_procedural", text="", icon='FILE_REFRESH')

            pcoll = _op._preview_collections.get("proc")
            if pcoll and "preview" in pcoll:
                row_img = box_preview.row()
                row_img.alignment = 'CENTER'
                row_img.template_icon(icon_value=pcoll["preview"].icon_id, scale=8.0)
            else:
                col_hint = box_preview.column(align=True)
                col_hint.alignment = 'CENTER'
                col_hint.label(text="Adjust a parameter above", icon='INFO')
                col_hint.label(text="to see the pattern live.")

            layout.separator()

            self._draw_target_brush_settings(layout, settings)

            layout.separator()

            # Generate operator
            row_exec = layout.row()
            row_exec.scale_y = 1.8
            row_exec.operator(
                "brushmaker.generate_procedural_alpha",
                text="Generate Procedural Brush",
                icon='BRUSH_DATA'
            )

        else:  # 'STAMP' Tab
            self._draw_stamp_tab(layout, context, scene, settings)

    def _draw_target_brush_settings(self, layout, settings):
        """Shared 'Target Brush Settings' box used by the Procedural and Stamp tabs."""
        box = layout.box()
        box.label(text="Target Brush Settings", icon='TOOL_SETTINGS')

        col_naming = box.column(align=True)
        col_naming.prop(settings, "brush_prefix")
        col_naming.prop(settings, "brush_type")
        col_naming.prop(settings, "stroke_method")
        col_naming.prop(settings, "map_mode")
        col_naming.prop(settings, "falloff_preset")

        col_sliders = box.column(align=True)
        row_str = col_sliders.row(align=True)
        row_str.prop(settings, "strength")
        row_str.prop(settings, "use_strength_pressure", text="", icon='STYLUS_PRESSURE')

        row_sz = col_sliders.row(align=True)
        row_sz.prop(settings, "size")
        row_sz.prop(settings, "use_size_pressure", text="", icon='STYLUS_PRESSURE')

        box_asset = box.box()
        box_asset.label(text="Asset Browser Settings", icon='ASSET_MANAGER')
        box_asset.prop(settings, "mark_as_asset")
        if settings.mark_as_asset:
            box_asset.prop(settings, "asset_library")
            if settings.asset_library != 'LOCAL':
                box_asset.prop(settings, "asset_catalog")

    def _draw_stamp_tab(self, layout, context, scene, settings):
        """Capture a heightmap alpha from a selected mesh surface."""
        # Output directory (shared with the other tabs)
        col = layout.column(align=True)
        col.label(text="Output Directory (Save target):", icon='FOLDER_REDIRECT')
        col.prop(settings, "directory_path", text="")
        if not settings.directory_path:
            box_warn = col.box()
            box_warn.alert = True
            box_warn.label(text="Please select an output folder first.", icon='ERROR')
            return

        layout.separator()

        # Active object / region guidance
        obj = context.active_object
        box_src = layout.box()
        box_src.label(text="Capture Source", icon='MESH_DATA')
        if not obj or obj.type != 'MESH':
            box_src.label(text="Select a mesh object.", icon='ERROR')
            return

        box_src.label(text=f"Object: {obj.name}", icon='OBJECT_DATA')
        box_src.prop(settings, "stamp_region_source", text="")

        if settings.stamp_region_source == 'SELECTION':
            n_sel = sum(1 for p in obj.data.polygons if p.select)
            if n_sel > 0:
                box_src.label(text=f"{n_sel} selected faces", icon='FACESEL')
            else:
                box_src.label(text="No faces selected yet.", icon='ERROR')
            box_src.label(text="Select faces in Edit Mode.", icon='BLANK1')
        else:  # VISIBLE
            n_vis = sum(1 for p in obj.data.polygons if not p.hide)
            n_tot = len(obj.data.polygons)
            if n_vis < n_tot:
                box_src.label(text=f"{n_vis} visible faces (isolated)", icon='HIDE_OFF')
            else:
                box_src.label(text="Nothing isolated — whole object.", icon='INFO')
            box_src.label(text="In Sculpt: make a Face Set, hover", icon='BLANK1')
            box_src.label(text="it and press Shift+H to isolate.", icon='BLANK1')

        layout.separator()

        # Capture settings
        box_cap = layout.box()
        box_cap.label(text="Capture Settings", icon='MOD_DISPLACE')
        box_cap.prop(settings, "stamp_projection")
        if settings.stamp_projection == 'VIEW':
            box_cap.label(text="Orbit to face the detail head-on.", icon='INFO')
        box_cap.prop(settings, "stamp_alpha_name")
        box_cap.prop(settings, "stamp_resolution")
        box_cap.prop(settings, "stamp_padding")

        col_post = box_cap.column(align=True)
        col_post.prop(settings, "stamp_contrast")
        col_post.prop(settings, "stamp_brightness")
        col_post.prop(settings, "stamp_edge_smooth")
        col_post.prop(settings, "stamp_invert")

        box_fade = box_cap.box()
        box_fade.label(text="Radial Vignette (Soft Edges)", icon='SPHERECURVE')
        box_fade.prop(settings, "stamp_use_radial_fade")
        if settings.stamp_use_radial_fade:
            box_fade.prop(settings, "stamp_radial_fade_power")

        layout.separator()

        # Result preview (populated after a capture)
        box_preview = layout.box()
        box_preview.label(text="Last Capture", icon='TEXTURE')
        pcoll = _op._preview_collections.get("stamp")
        if pcoll and "preview" in pcoll:
            row_img = box_preview.row()
            row_img.alignment = 'CENTER'
            row_img.template_icon(icon_value=pcoll["preview"].icon_id, scale=8.0)
        else:
            col_hint = box_preview.column(align=True)
            col_hint.alignment = 'CENTER'
            col_hint.label(text="No capture yet.", icon='INFO')

        layout.separator()

        self._draw_target_brush_settings(layout, settings)

        layout.separator()

        row_exec = layout.row()
        row_exec.scale_y = 1.8
        row_exec.operator(
            "brushmaker.capture_stamp",
            text="Capture Stamp & Create Brush",
            icon='BRUSH_DATA'
        )


def register():
    bpy.utils.register_class(BRUSHMAKER_UL_file_list)
    bpy.utils.register_class(BRUSHMAKER_PT_sidebar_panel)

def unregister():
    bpy.utils.unregister_class(BRUSHMAKER_PT_sidebar_panel)
    bpy.utils.unregister_class(BRUSHMAKER_UL_file_list)
