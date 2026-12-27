import bpy
from bpy.props import BoolProperty, StringProperty, EnumProperty
from bpy.app.translations import pgettext_iface as iface_

from . import log, monitor, worker


def _update_enabled(self, context):
    monitor.reset_last()
    if self.enabled:
        monitor.ensure_started()
    else:
        worker.stop()


def _update_verbose(self, context):
    log.set_verbose(self.verbose)


def _update_profile(self, context):
    monitor.invalidate_layers()
    monitor.reset_last()


def _update_profile_json(self, context):
    monitor.invalidate_layers()


def _items_object(self, context):
    return monitor.enum_items("object")


def _items_edit(self, context):
    return monitor.enum_items("edit")


def _items_sculpt(self, context):
    return monitor.enum_items("sculpt")


def _items_profile(self, context):
    return monitor.profile_enum_items()


_STATUS_TEXT = {
    worker.ST_OFF: "Off",
    worker.ST_CONNECTING: "Connecting",
    worker.ST_NEED_AUTH: "Authorization needed",
    worker.ST_AUTHORIZING: "Waiting for approval",
    worker.ST_READY: "Connected",
    worker.ST_NO_DEVICE: "No device",
    worker.ST_ERROR: "Error",
}
_STATUS_ICON = {
    worker.ST_OFF: 'RADIOBUT_OFF',
    worker.ST_CONNECTING: 'SORTTIME',
    worker.ST_NEED_AUTH: 'KEY_HLT',
    worker.ST_AUTHORIZING: 'SORTTIME',
    worker.ST_READY: 'CHECKMARK',
    worker.ST_NO_DEVICE: 'ERROR',
    worker.ST_ERROR: 'ERROR',
}


def _detail_text(detail, args):
    text = iface_(detail)
    if args:
        try:
            text = text % args
        except (TypeError, ValueError):
            text = iface_(detail)
    return text


class CM2Preferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    enabled: BoolProperty(
        name="Auto-switch",
        description="Switch the CM-2 layer automatically when the Blender mode changes",
        default=False,
        update=_update_enabled,
    )
    profile_index: EnumProperty(
        name="Profile",
        description=("Which CM-2 profile the add-on controls. Leave as-is if you have only one; "
                     "change it only when you use multiple profiles in Input"),
        items=_items_profile,
        update=_update_profile,
    )
    object_layer: EnumProperty(
        name="Object Mode", items=_items_object,
    )
    edit_layer: EnumProperty(
        name="Edit Mode", items=_items_edit,
    )
    sculpt_layer: EnumProperty(
        name="Sculpt Mode", items=_items_sculpt,
    )
    profile_json: StringProperty(
        name="Profile JSON (fallback)",
        description="When layer names can't be detected automatically, point this to an exported profile JSON",
        subtype='FILE_PATH',
        default="",
        update=_update_profile_json,
    )
    verbose: BoolProperty(
        name="Verbose Log",
        description="Print detailed logs to the system console (for debugging)",
        default=False,
        update=_update_verbose,
    )

    def draw(self, context):
        layout = self.layout
        st, detail, dargs = worker.status()

        row = layout.row(align=True)
        row.operator("cm2.connect", icon='PLUGIN')
        row.operator("cm2.clear_auth", icon='TRASH')

        box = layout.box()
        box.label(text="%s: %s" % (iface_("Status"),
                                   iface_(_STATUS_TEXT.get(st, st))),
                  icon=_STATUS_ICON.get(st, 'DOT'))
        if detail:
            box.label(text=_detail_text(detail, dargs))

        layout.prop(self, "verbose")

        if st != worker.ST_READY:
            return

        layout.separator()
        layout.prop(self, "enabled")

        layout.prop(self, "profile_index")

        col = layout.column(align=True)
        for prop, slot in (("object_layer", "object"),
                           ("edit_layer", "edit"),
                           ("sculpt_layer", "sculpt")):
            r = col.row(align=True)
            r.prop(self, prop)
            op = r.operator("cm2.capture", text="", icon='IMPORT')
            op.slot = slot

        row2 = layout.row(align=True)
        row2.operator("cm2.resync", icon='FILE_REFRESH')
        row2.operator("cm2.reload_names", icon='FILE_REFRESH')

        if monitor.layer_source() != "names":
            layout.prop(self, "profile_json")


class CM2_OT_connect(bpy.types.Operator):
    bl_idname = "cm2.connect"
    bl_label = "Connect to Input"
    bl_description = "Connect to the Input app, requesting authorization if there's no saved credential"

    def execute(self, context):
        monitor.ensure_started()
        worker.request_authorize()
        self.report({'INFO'},
                    iface_("Trying to connect to Input. When the approval dialog appears, click Allow."))
        return {'FINISHED'}


class CM2_OT_resync(bpy.types.Operator):
    bl_idname = "cm2.resync"
    bl_label = "Re-sync Layer"
    bl_description = "Re-send the layer for the current Blender mode"

    def execute(self, context):
        monitor.reset_last()
        worker.resync()
        return {'FINISHED'}


class CM2_OT_clear_auth(bpy.types.Operator):
    bl_idname = "cm2.clear_auth"
    bl_label = "Clear Credentials"
    bl_description = "Delete the saved Input authorization"

    def execute(self, context):
        worker.clear_auth()
        self.report({'INFO'}, iface_("Cleared CM-2 credentials."))
        return {'FINISHED'}


class CM2_OT_capture(bpy.types.Operator):
    bl_idname = "cm2.capture"
    bl_label = "Capture Current Layer"
    bl_description = "Capture the layer the pad is currently on into this field (must be connected)"

    slot: StringProperty(default="object", options={'HIDDEN'})

    def execute(self, context):
        if not worker.is_running():
            self.report({'WARNING'}, iface_("Connect with 'Connect to Input' first."))
            return {'CANCELLED'}
        worker.capture(self.slot)
        self.report({'INFO'}, iface_("Reading the current layer..."))
        return {'FINISHED'}


class CM2_OT_reload_names(bpy.types.Operator):
    bl_idname = "cm2.reload_names"
    bl_label = "Reload Profile"
    bl_description = "Re-read layer names from Input storage or the selected JSON"

    def execute(self, context):
        monitor.refresh_cache()
        if monitor.layer_source() == "names":
            self.report({'INFO'}, iface_("Refreshed list from layer names"))
        else:
            self.report({'INFO'}, iface_("Refreshed list with layer numbers"))
        return {'FINISHED'}


classes = (
    CM2Preferences,
    CM2_OT_connect,
    CM2_OT_resync,
    CM2_OT_clear_auth,
    CM2_OT_capture,
    CM2_OT_reload_names,
)
