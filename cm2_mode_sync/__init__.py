import bpy

from . import i18n, monitor, prefs, worker


def register():
    i18n.register()
    for cls in prefs.classes:
        bpy.utils.register_class(cls)
    monitor.start_timer()
    p = monitor.get_prefs()
    if p and p.enabled:
        monitor.ensure_started()


def unregister():
    monitor.stop_timer()
    worker.stop()
    for cls in reversed(prefs.classes):
        bpy.utils.unregister_class(cls)
    i18n.unregister()
