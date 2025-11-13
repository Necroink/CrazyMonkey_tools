bl_info = {
    "name": "CrazyMonkey Tools",
    "author": "Ian MacDonald + GPT-5",
    "version": (1, 1),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar > CrazyMonkey",
    "description": "Scene cleanup and optimization toolset",
    "category": "Object",
    "icon": "BLENDER"
}

import bpy
import bmesh
from bpy.types import Operator, Panel, AddonPreferences, PropertyGroup
from bpy.props import BoolProperty, PointerProperty, FloatProperty
from bpy.app.handlers import persistent

# ------------------------------------------------------------------------
#  PROPERTY STORAGE (for checkboxes)
# ------------------------------------------------------------------------
class CMProperties(PropertyGroup):
    clean_orphans: BoolProperty(name="Delete Orphan Data", default=True)
    remove_doubles: BoolProperty(name="Remove Duplicate Vertices", default=True)
    apply_transforms: BoolProperty(name="Apply Rotation/Scale", default=True)
    organize_collections: BoolProperty(name="Organize by Type", default=True)
    delete_duplicate_geo: BoolProperty(name="Delete Duplicate Geometry", default=True)
    shader_management: BoolProperty(name="Manage Shaders", default=True)
    progress: FloatProperty(name="Progress", default=0.0, min=0.0, max=1.0)

# ------------------------------------------------------------------------
#  CLEANUP OPERATOR
# ------------------------------------------------------------------------
class CRAZYMONKEY_OT_cleanup(Operator):
    bl_idname = "crazymonkey.cleanup"
    bl_label = "Run Cleanup"
    bl_description = "Clean scene: orphan data, transforms, duplicate geometry, shaders"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        props = context.scene.cm_props
        total_tasks = 6
        done = 0

        def update_progress(label):
            nonlocal done
            done += 1
            props.progress = done / total_tasks
            bpy.context.area.tag_redraw()
            self.report({'INFO'}, f"{label} ({int(props.progress*100)}%)")

        # ----- TASKS -----
        if props.clean_orphans:
            try:
                bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
            except Exception:
                pass
            update_progress("Deleted Orphan Data")

        if props.remove_doubles:
            for obj in bpy.data.objects:
                if obj.type == 'MESH':
                    try:
                        me = obj.data
                        bm = bmesh.new()
                        bm.from_mesh(me)
                        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0001)
                        bm.to_mesh(me)
                        bm.free()
                    except Exception:
                        pass
            update_progress("Removed Duplicate Vertices")

        if props.apply_transforms:
            for obj in bpy.data.objects:
                try:
                    if obj.library or obj.instance_type != 'NONE':
                        continue
                    bpy.context.view_layer.objects.active = obj
                    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
                except Exception:
                    pass
            update_progress("Applied Transforms")

        if props.organize_collections:
            col_dict = {}
            for obj in bpy.data.objects:
                try:
                    cname = f"{obj.type}_COL"
                    if cname not in bpy.data.collections:
                        col_dict[cname] = bpy.data.collections.new(cname)
                        bpy.context.scene.collection.children.link(col_dict[cname])
                    if obj.name not in col_dict[cname].objects:
                        for c in obj.users_collection:
                            c.objects.unlink(obj)
                        col_dict[cname].objects.link(obj)
                except Exception:
                    pass
            update_progress("Organized Collections")

        if props.delete_duplicate_geo:
            seen = set()
            for obj in bpy.data.objects:
                if obj.type == 'MESH' and not obj.modifiers:
                    try:
                        verts = tuple(sorted([tuple(v.co) for v in obj.data.vertices]))
                        if verts in seen:
                            bpy.data.objects.remove(obj, do_unlink=True)
                        else:
                            seen.add(verts)
                    except Exception:
                        pass
            update_progress("Deleted Duplicate Geometry")

        if props.shader_management:
            try:
                for mat in bpy.data.materials:
                    if mat.users > 1:
                        mat = mat.copy()
                for mat in list(bpy.data.materials):
                    if mat.users == 0:
                        bpy.data.materials.remove(mat)
            except Exception:
                pass
            update_progress("Managed Shaders")

        props.progress = 1.0
        self.report({'INFO'}, "✅ Scene cleanup complete.")
        return {'FINISHED'}

# ------------------------------------------------------------------------
#  PANEL
# ------------------------------------------------------------------------
class CRAZYMONKEY_PT_panel(Panel):
    bl_label = "Scene Cleanup Tool v1.1"
    bl_idname = "CRAZYMONKEY_PT_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "CrazyMonkey"

    def draw(self, context):
        layout = self.layout
        props = context.scene.cm_props

        box = layout.box()
        box.label(text="Cleanup Options", icon="PREFERENCES")

        box.prop(props, "clean_orphans")
        box.prop(props, "remove_doubles")
        box.prop(props, "apply_transforms")
        box.prop(props, "organize_collections")
        box.prop(props, "delete_duplicate_geo")
        box.prop(props, "shader_management")

        layout.separator()
        layout.operator("crazymonkey.cleanup", icon='BRUSH_DATA')
        layout.separator()

        # Progress Bar
        layout.label(text="Progress:")
        row = layout.row()
        row.prop(props, "progress", text="")

# ------------------------------------------------------------------------
#  REGISTER
# ------------------------------------------------------------------------
classes = (
    CMProperties,
    CRAZYMONKEY_OT_cleanup,
    CRAZYMONKEY_PT_panel,
)

def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.cm_props = PointerProperty(type=CMProperties)
    print("✅ CrazyMonkey Tools v1.1 loaded")

def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    del bpy.types.Scene.cm_props
    print("❌ CrazyMonkey Tools unloaded")

if __name__ == "__main__":
    register()
