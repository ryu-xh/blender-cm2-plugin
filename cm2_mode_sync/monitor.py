"""
블렌더 모드 감시
"""

import os

import bpy
from bpy.app.translations import pgettext_iface as iface_

from . import focus, log, profiles, worker
from .const import TIMER_INTERVAL, CONFIG_DIR, AUTH_FILE, MAX_LAYERS, MAX_PROFILES

_last_layer = None
_last_profile = None
_reclaim_key = None

_layer_cache = None
_profile_cache = None
_SLOT_PROP = {"object": "object_layer", "edit": "edit_layer", "sculpt": "sculpt_layer"}
# items 콜백이 반환한 리스트를 블렌더가 GC할 수 있음
_items_ref = {"object": [], "edit": [], "sculpt": [], "profile": []}


def auth_path():
    cfg = bpy.utils.user_resource('CONFIG', path=CONFIG_DIR, create=True)
    return os.path.join(cfg, AUTH_FILE)


def get_prefs():
    addon = bpy.context.preferences.addons.get(__package__)
    return addon.preferences if addon else None


def ensure_started():
    prefs = get_prefs()
    invalidate_layers()
    worker.start(auth_path(), verbose=bool(prefs and prefs.verbose))


def reset_last():
    global _last_layer
    _last_layer = None


def invalidate_layers():
    global _layer_cache
    _layer_cache = None


def _profile_index(prefs):
    try:
        return int(prefs.profile_index) if prefs is not None else 0
    except (TypeError, ValueError):
        return 0


def refresh_cache():
    global _layer_cache, _profile_cache
    prefs = get_prefs()
    dtype, serial, _ = worker.device_meta()

    profs = profiles.read_profiles(dtype, serial)
    if not profs and prefs is not None and prefs.profile_json:
        profs = profiles.read_profiles_from_file(prefs.profile_json)
    _profile_cache = profs

    pidx = _profile_index(prefs)
    layers = profiles.read_layers(dtype, serial, pidx)
    if not layers and prefs is not None and prefs.profile_json:
        layers = profiles.read_layers_from_file(prefs.profile_json, pidx)
    _layer_cache = layers


def layer_source():
    return "names" if _layer_cache else "numbers"


def enum_items(slot):
    items = []
    if slot == "sculpt":
        items.append(("0", iface_("Do nothing"),
                      iface_("Don't change the layer in Sculpt mode")))
    if _layer_cache:
        for idx, name in _layer_cache:
            items.append((str(idx), "%d · %s" % (idx, name), ""))
    else:
        for i in range(1, MAX_LAYERS + 1):
            items.append((str(i), iface_("Layer %d") % i, ""))
    _items_ref[slot] = items
    return items


def profile_enum_items():
    items = []
    if _profile_cache:
        for idx, name in _profile_cache:
            items.append((str(idx), "%d · %s" % (idx, name), ""))
    else:
        for i in range(MAX_PROFILES):
            items.append((str(i), iface_("Profile %d") % i, ""))
    _items_ref["profile"] = items
    return items


def _to_layer(enum_value):
    try:
        n = int(enum_value)
    except (TypeError, ValueError):
        return None
    return n if n > 0 else None


def layer_for_mode(mode, prefs):
    if mode == 'OBJECT':
        return _to_layer(prefs.object_layer)
    if mode.startswith('EDIT'):
        return _to_layer(prefs.edit_layer)
    if mode == 'SCULPT':
        return _to_layer(prefs.sculpt_layer)
    return None


def _managed_layers(prefs):
    out = set()
    for p in ("object_layer", "edit_layer", "sculpt_layer"):
        n = _to_layer(getattr(prefs, p, "0"))
        if n:
            out.add(n)
    return out


def _reclaim(target, device_layer):
    global _reclaim_key
    key = (device_layer, target)
    if key == _reclaim_key:
        return
    _reclaim_key = key
    worker.set_want(target)
    worker.resync()


def _maybe_correct(prefs, device_layer):
    if not prefs.enabled or not worker.is_running():
        return
    target = layer_for_mode(bpy.context.mode, prefs)
    if target is None or device_layer == target:
        return
    foc = focus.blender_has_focus()
    if foc is False:
        return
    if foc is None and device_layer not in _managed_layers(prefs):
        return
    _reclaim(target, device_layer)


def _focus_reclaim(prefs, target):
    global _reclaim_key
    if target is None or focus.blender_has_focus() is not True:
        _reclaim_key = None
        return
    dev = worker.current_layer()
    if dev is None or dev == target:
        _reclaim_key = None
        return
    log.d("focus-reclaim: dev=%s -> target=%s", dev, target)
    _reclaim(target, dev)


def _apply_results(prefs):
    for r in worker.results():
        if r[0] == "capture_ok":
            _, slot, layer = r
            prop = _SLOT_PROP.get(slot)
            if prop is not None:
                try:
                    setattr(prefs, prop, str(layer))
                    reset_last()
                except (TypeError, ValueError):
                    pass
        elif r[0] == "device_changed":
            _maybe_correct(prefs, r[1])


def _tick():
    global _last_layer, _last_profile
    prefs = get_prefs()
    if prefs is None:
        return TIMER_INTERVAL
    if worker.status()[0] == worker.ST_READY and _layer_cache is None:
        refresh_cache()
    _apply_results(prefs)
    if not prefs.enabled or not worker.is_running():
        return TIMER_INTERVAL
    if prefs.profile_index != _last_profile:
        _last_profile = prefs.profile_index
        worker.set_profile(_profile_index(prefs))
    layer = layer_for_mode(bpy.context.mode, prefs)
    if layer and layer != _last_layer:
        _last_layer = layer
        worker.set_want(layer)
    _focus_reclaim(prefs, layer)
    return TIMER_INTERVAL


def start_timer():
    global _reclaim_key
    reset_last()
    _reclaim_key = None
    invalidate_layers()
    if not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick, first_interval=1.0, persistent=True)


def stop_timer():
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
