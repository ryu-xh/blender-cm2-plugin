import json
import os

from . import log


def load(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
    except FileNotFoundError:
        pass
    except Exception as ex:
        log.w("could not read auth file: %r", ex)
    return {}


def save(path, data):
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f)
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, path)
        return True
    except Exception as ex:
        log.e("could not write auth file: %r", ex)
        return False


def clear(path):
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
    except Exception as ex:
        log.w("could not remove auth file: %r", ex)
