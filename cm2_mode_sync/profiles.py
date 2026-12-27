import json
import os
import sys


def input_data_dir():
    """
    Input 앱 데이터 폴더

    Linux는 확인 안해서 모름
    """
    if sys.platform == "win32":
        base = os.environ.get("APPDATA")
        return os.path.join(base, "input") if base else None
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/Application Support/input")
    cfg = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    for name in ("Input", "input", "input-linux"):
        p = os.path.join(cfg, name)
        if os.path.isdir(p):
            return p
    return os.path.join(cfg, "Input")


def _keymap_candidates(device_type, serial):
    base = input_data_dir()
    if not base:
        return []
    devices = os.path.join(base, "devices")
    out = []
    if device_type and serial:
        out.append(os.path.join(devices, "serial-%s-%s" % (device_type, serial),
                                "keymap.json"))
    try:
        for name in sorted(os.listdir(devices)):
            km = os.path.join(devices, name, "keymap.json")
            if km not in out:
                out.append(km)
    except OSError:
        pass
    return out


def _extract_layers(data, profile_index):
    layers = None
    if isinstance(data, dict):
        profs = data.get("profiles")
        if isinstance(profs, list) and 0 <= profile_index < len(profs) \
                and isinstance(profs[profile_index], dict):
            layers = profs[profile_index].get("layers")
        if layers is None and isinstance(data.get("profile"), dict):
            layers = data["profile"].get("layers")
        if layers is None and isinstance(data.get("layers"), list):
            layers = data["layers"]
    if not isinstance(layers, list):
        return []
    out = []
    for i, ly in enumerate(layers):
        name = ly.get("name") if isinstance(ly, dict) else None
        out.append((i + 1, name or ("Layer %d" % (i + 1))))
    return out


def _extract_profiles(data):
    if not isinstance(data, dict):
        return []
    profs = data.get("profiles")
    if isinstance(profs, list):
        out = []
        for i, p in enumerate(profs):
            name = p.get("name") if isinstance(p, dict) else None
            out.append((i, name or ("Profile %d" % i)))
        return out
    
    if isinstance(data.get("profile"), dict):
        return [(0, data["profile"].get("name") or "Profile 0")]
    return []


def read_profiles(device_type=None, serial=None):
    for path in _keymap_candidates(device_type, serial):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue
        profs = _extract_profiles(data)
        if profs:
            return profs
    return []


def read_profiles_from_file(path):
    if not path:
        return []
    try:
        with open(os.path.expanduser(path), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return []
    return _extract_profiles(data)


def read_layers(device_type=None, serial=None, profile_index=0):
    for path in _keymap_candidates(device_type, serial):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue
        layers = _extract_layers(data, profile_index)
        if layers:
            return layers
    return []


def read_layers_from_file(path, profile_index=0):
    if not path:
        return []
    try:
        with open(os.path.expanduser(path), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return []
    return _extract_layers(data, profile_index)
