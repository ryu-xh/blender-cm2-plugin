"""
활성화 된 창 감지

리눅스 환경은 X11/Wayland 확인 안했음
"""

import os
import sys

_probe = None
_unavailable = False


def _probe_windows():
    import ctypes
    user32 = ctypes.windll.user32
    user32.GetForegroundWindow.restype = ctypes.c_void_p
    user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p,
                                                ctypes.POINTER(ctypes.c_ulong)]
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return False
    pid = ctypes.c_ulong(0)
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value == os.getpid()


_mac = {}


def _probe_macos():
    import ctypes
    if not _mac:
        objc = ctypes.cdll.LoadLibrary("/usr/lib/libobjc.dylib")
        ctypes.cdll.LoadLibrary(
            "/System/Library/Frameworks/AppKit.framework/AppKit")
        objc.objc_getClass.restype = ctypes.c_void_p
        objc.objc_getClass.argtypes = [ctypes.c_char_p]
        objc.sel_registerName.restype = ctypes.c_void_p
        objc.sel_registerName.argtypes = [ctypes.c_char_p]
        _mac["objc"] = objc
        _mac["cls"] = objc.objc_getClass(b"NSWorkspace")
        _mac["shared"] = objc.sel_registerName(b"sharedWorkspace")
        _mac["front"] = objc.sel_registerName(b"frontmostApplication")
        _mac["pid"] = objc.sel_registerName(b"processIdentifier")
    objc = _mac["objc"]
    objc.objc_msgSend.restype = ctypes.c_void_p
    objc.objc_msgSend.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    ws = objc.objc_msgSend(_mac["cls"], _mac["shared"])
    app = objc.objc_msgSend(ws, _mac["front"])
    if not app:
        return None
    objc.objc_msgSend.restype = ctypes.c_int
    objc.objc_msgSend.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    return objc.objc_msgSend(app, _mac["pid"]) == os.getpid()


def _pick():
    if sys.platform == "win32":
        return _probe_windows
    if sys.platform == "darwin":
        return _probe_macos
    return None


def blender_has_focus():
    global _probe, _unavailable
    if _unavailable:
        return None
    if _probe is None:
        _probe = _pick()
        if _probe is None:
            _unavailable = True
            return None
    try:
        return _probe()
    except Exception:
        _unavailable = True
        return None
