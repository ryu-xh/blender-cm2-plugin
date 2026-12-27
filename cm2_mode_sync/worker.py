"""
워커 스레드
"""

import json
import queue
import threading
import time

from . import log, storage
from .const import (HOST, PORT, PATH, APP_NAME, RECONNECT_DELAY, AUTH_WAIT,
                    RATE_LIMITED)
from .rpc import InputRPC, RPCError
from .transport import WSError, WSClosed

ST_OFF = "off"
ST_CONNECTING = "connecting"
ST_NEED_AUTH = "need_auth"
ST_AUTHORIZING = "authorizing"
ST_READY = "ready"
ST_NO_DEVICE = "no_device"
ST_ERROR = "error"


class SyncWorker(threading.Thread):
    def __init__(self, auth_path):
        super().__init__(name="cm2-sync", daemon=True)
        self._auth_path = auth_path
        self._cmd_q = queue.Queue()
        self._stop = threading.Event()

        self.status = ST_OFF
        self.detail = ""
        self.detail_args = ()

        self._result_q = queue.Queue()
        self.device_layer = None
        self.device_type = None
        self.device_serial = None
        self.device_profile_index = 0

        self._rpc = None
        self._device_id = None
        self._want = None
        self._sent = None
        self._profile_index = 0
        self._auth = {}
        self._authorize_requested = False
        self._disconnect = False
        self._pending_device_refresh = False
        self._pending_info_check = False

    # 메인 스레드용 API
    def post(self, kind, value=None):
        self._cmd_q.put((kind, value))

    def stop(self):
        self._stop.set()
        self._cmd_q.put(("stop", None))

    # 스레드 본체
    def run(self):
        self._auth = storage.load(self._auth_path)
        log.i("worker started (token saved: %s)", bool(self._auth.get("token")))
        while not self._stop.is_set():
            have_token = bool(self._auth.get("applicationId") and self._auth.get("token"))
            if not have_token and not self._authorize_requested:
                self._set_status(ST_NEED_AUTH, "Press 'Connect to Input' to authorize")
                self._wait_idle_for_authorize()
                continue
            try:
                self._connect_and_serve()
            except (WSError, WSClosed) as ex:
                log.w("connection issue: %s", ex)
                self._set_status(ST_CONNECTING, "Not connected - is Input running?")
            except Exception as ex:
                log.e("worker error: %r", ex)
                self._set_status(ST_ERROR, str(ex))
            finally:
                self._close_rpc()
            if self._stop.is_set():
                break
            self._interruptible_sleep(RECONNECT_DELAY)
        self._set_status(ST_OFF)
        log.i("worker stopped")

    # 연결 후 운영
    def _connect_and_serve(self):
        self._disconnect = False
        self._set_status(ST_CONNECTING, "Connecting to Input")
        rpc = InputRPC()
        rpc.on_notify = self._on_notify
        rpc.connect(HOST, PORT, PATH)
        self._rpc = rpc
        log.i("connected to Input")

        if self._authorize_requested:
            self._authorize_requested = False
            if not self._do_authorize():
                return
        else:
            if not self._authenticate():
                return

        self._refresh_device()
        self._serve_loop()

    def _authenticate(self):
        app_id = self._auth.get("applicationId")
        token = self._auth.get("token")
        try:
            res = self._rpc.call("authenticate",
                                 {"applicationId": app_id, "token": token})
        except RPCError as ex:
            log.w("authenticate failed: %s", ex)
            self._forget_auth("Saved authorization expired; please authorize again")
            return False
        if res and res.get("authenticated"):
            log.i("authenticated with stored token")
            return True
        self._forget_auth("Authorization rejected; please authorize again")
        return False

    def _do_authorize(self):
        self._set_status(ST_AUTHORIZING, "Approve in the Input app")
        log.i("requesting authorization (waiting up to %.0fs)...", AUTH_WAIT)
        try:
            res = self._rpc.call("requestAuthorization",
                                 {"applicationName": APP_NAME},
                                 timeout=AUTH_WAIT)
        except RPCError as ex:
            log.w("authorization denied: %s", ex)
            self._set_status(ST_NEED_AUTH, "Authorization denied")
            return False
        except WSError:
            self._set_status(ST_NEED_AUTH, "Authorization timed out")
            return False
        res = res or {}
        app_id = res.get("applicationId")
        token = res.get("token")
        if not app_id or not token:
            self._set_status(ST_ERROR, "Bad authorization response")
            log.e("unexpected authorize result: %r", res)
            return False
        self._auth = {"applicationId": app_id, "token": token}
        storage.save(self._auth_path, self._auth)
        log.i("authorized; token saved")
        return True

    def _refresh_device(self):
        res = self._rpc.call("getDevices")
        log.d("getDevices = %s", json.dumps(res, ensure_ascii=False))
        devices = res if isinstance(res, list) else (res or {}).get("devices", [])
        self._device_id = self._pick_device(devices)
        if self._device_id is None:
            self._set_status(ST_NO_DEVICE, "CM-2 not found")
            log.w("no device found among: %r", devices)
            return
        log.i("using device %r", self._device_id)
        self._init_sent_from_device()
        self._set_status(ST_READY, "Connected")

    @staticmethod
    def _pick_device(devices):
        if not devices:
            return None
        for dev in devices:
            if "micro" in str(dev.get("deviceType", "")).lower():
                return dev.get("id")
        return devices[0].get("id")

    def _read_current_layer(self):
        info = self._rpc.call("getDeviceInfo", {"deviceId": self._device_id})
        log.d("getDeviceInfo = %s", json.dumps(info, ensure_ascii=False))
        return ((info or {}).get("deviceStatus") or {}).get("selectedLayerIndex")

    def _init_sent_from_device(self):
        try:
            info = self._rpc.call("getDeviceInfo", {"deviceId": self._device_id})
        except Exception as ex:
            log.d("getDeviceInfo failed (non-fatal): %r", ex)
            return
        log.d("getDeviceInfo = %s", json.dumps(info, ensure_ascii=False))
        info = info or {}
        self.device_type = info.get("deviceType")
        self.device_serial = info.get("serialNumber")
        status = info.get("deviceStatus") or {}
        pidx = status.get("selectedProfileIndex")
        if isinstance(pidx, int):
            self.device_profile_index = pidx
        cur = status.get("selectedLayerIndex")
        if isinstance(cur, int):
            self._sent = cur
            self.device_layer = cur
            log.d("device currently on layer %s", cur)

    def _serve_loop(self):
        self._pending_device_refresh = False
        while not self._stop.is_set() and not self._disconnect:
            # 레이어 조정
            if (self._device_id is not None and self._want is not None
                    and self._want != self._sent):
                self._apply_layer(self._want)
                continue
            # 기기 목록 갱신
            if self._pending_device_refresh:
                self._pending_device_refresh = False
                self._refresh_device()
                continue
            # 현재 레이어 확인
            if self._pending_info_check:
                self._pending_info_check = False
                try:
                    layer = self._read_current_layer()
                except Exception as ex:
                    log.d("info check read failed: %r", ex)
                    layer = None
                if isinstance(layer, int):
                    self._report_device_layer(layer)
                continue
            # 서버 알림 처리
            if self._rpc.ws.readable(0.0):
                self._rpc.pump(timeout=0.0)
                continue
            # 명령 처리
            try:
                kind, value = self._cmd_q.get(timeout=0.1)
                self._handle_cmd(kind, value)
            except queue.Empty:
                pass

    def _apply_layer(self, layer):
        params = {"deviceId": self._device_id,
                  "profileIndex": self._profile_index,
                  "layerIndex": layer}
        try:
            self._rpc.call("setActiveProfileLayer", params)
        except RPCError as ex:
            if ex.code == RATE_LIMITED:
                log.d("rate limited; will retry")
                time.sleep(0.3)
                return
            log.w("setActiveProfileLayer error: %s", ex)
            self._set_status(ST_ERROR, "Layer %s switch failed: %s", layer, ex.message)
            self._sent = layer
            return
        self._sent = layer
        self.device_layer = layer
        log.i("switched to layer %s (profile %s)", layer, self._profile_index)
        self._set_status(ST_READY, "Layer %s", layer)

    # 명령 처리
    def _handle_cmd(self, kind, value):
        if kind == "stop":
            self._stop.set()
        elif kind == "set_want":
            self._want = value
        elif kind == "set_profile":
            self._profile_index = value
            self._sent = None
        elif kind == "authorize":
            self._authorize_requested = True
        elif kind == "resync":
            self._sent = None
        elif kind == "capture":
            self._do_capture(value)
        elif kind == "clear_auth":
            self._forget_auth("Credentials cleared")
            self._authorize_requested = False
            self._disconnect = True

    def _do_capture(self, slot):
        if self._rpc is None or self._device_id is None:
            log.w("capture requested but not connected yet")
            self._result_q.put(("capture_fail", slot))
            return
        try:
            layer = self._read_current_layer()
        except Exception as ex:
            log.w("capture getDeviceInfo failed: %r", ex)
            self._result_q.put(("capture_fail", slot))
            return
        if isinstance(layer, int):
            self.device_layer = layer
            self._result_q.put(("capture_ok", slot, layer))
            log.i("captured layer %s for '%s'", layer, slot)
        else:
            self._result_q.put(("capture_fail", slot))

    def _on_notify(self, method, params):
        log.d("notify %s %s", method, params)
        if method == "devicesUpdated":
            self._pending_device_refresh = True
        elif method == "deviceInfoChanged":
            layer = self._layer_from_info_params(params)
            if isinstance(layer, int):
                self._report_device_layer(layer)
            else:
                self._pending_info_check = True

    @staticmethod
    def _layer_from_info_params(params):
        def find(d):
            if isinstance(d, dict):
                st = d.get("deviceStatus")
                if isinstance(st, dict) and isinstance(st.get("selectedLayerIndex"), int):
                    return st["selectedLayerIndex"]
                for v in d.values():
                    r = find(v)
                    if r is not None:
                        return r
            elif isinstance(d, list):
                for v in d:
                    r = find(v)
                    if r is not None:
                        return r
            return None
        return find(params)

    def _report_device_layer(self, layer):
        self.device_layer = layer
        self._result_q.put(("device_changed", layer))

    def _forget_auth(self, detail):
        self._auth = {}
        storage.clear(self._auth_path)
        self._set_status(ST_NEED_AUTH, detail)

    def _set_status(self, status, detail="", *args):
        self.status = status
        self.detail = detail
        self.detail_args = args

    def _close_rpc(self):
        if self._rpc is not None:
            try:
                self._rpc.close()
            except Exception:
                pass
            self._rpc = None
        self._device_id = None
        self._sent = None

    def _wait_idle_for_authorize(self):
        while not self._stop.is_set() and not self._authorize_requested:
            try:
                kind, value = self._cmd_q.get(timeout=0.25)
                self._handle_cmd(kind, value)
            except queue.Empty:
                pass

    def _interruptible_sleep(self, seconds):
        end = time.monotonic() + seconds
        while not self._stop.is_set():
            remaining = end - time.monotonic()
            if remaining <= 0:
                return
            try:
                kind, value = self._cmd_q.get(timeout=min(remaining, 0.25))
                self._handle_cmd(kind, value)
                if self._authorize_requested:
                    return
            except queue.Empty:
                pass


_worker = None


def start(auth_path, verbose=False):
    global _worker
    log.set_verbose(verbose)
    if _worker is not None and _worker.is_alive():
        return _worker
    _worker = SyncWorker(auth_path)
    _worker.start()
    return _worker


def stop():
    global _worker
    if _worker is not None:
        _worker.stop()
        _worker = None


def is_running():
    return _worker is not None and _worker.is_alive()


def set_want(layer):
    if _worker is not None:
        _worker.post("set_want", layer)


def set_profile(index):
    if _worker is not None:
        _worker.post("set_profile", index)


def request_authorize():
    if _worker is not None:
        _worker.post("authorize")


def resync():
    if _worker is not None:
        _worker.post("resync")


def clear_auth():
    if _worker is not None:
        _worker.post("clear_auth")


def capture(slot):
    if _worker is not None:
        _worker.post("capture", slot)


def results():
    out = []
    if _worker is not None:
        q = _worker._result_q
        while True:
            try:
                out.append(q.get_nowait())
            except queue.Empty:
                break
    return out


def device_meta():
    if _worker is not None:
        return _worker.device_type, _worker.device_serial, _worker.device_profile_index
    return None, None, 0


def current_layer():
    return _worker.device_layer if _worker is not None else None


def status():
    if _worker is not None and _worker.is_alive():
        return _worker.status, _worker.detail, _worker.detail_args
    return ST_OFF, "", ()
