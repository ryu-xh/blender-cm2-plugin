import time

_verbose = False
_PREFIX = "[CM2]"


def set_verbose(value):
    global _verbose
    _verbose = bool(value)


def _emit(level, msg, args):
    try:
        text = (msg % args) if args else msg
    except Exception:
        text = "%s %r" % (msg, args)
    print("%s %s %-5s %s" % (_PREFIX, time.strftime("%H:%M:%S"), level, text), flush=True)


def i(msg, *args):
    if _verbose:
        _emit("INFO", msg, args)


def w(msg, *args):
    _emit("WARN", msg, args)


def e(msg, *args):
    _emit("ERROR", msg, args)


def d(msg, *args):
    if _verbose:
        _emit("DEBUG", msg, args)
