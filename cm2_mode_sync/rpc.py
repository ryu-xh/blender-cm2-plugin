import json
import time

from . import log
from .const import RPC_MIN_INTERVAL
from .transport import MiniWS, WSError


class RPCError(Exception):
    def __init__(self, code, message, data=None):
        super().__init__("RPC error %s: %s" % (code, message))
        self.code = code
        self.message = message
        self.data = data


class InputRPC:
    def __init__(self, min_interval=RPC_MIN_INTERVAL):
        self.ws = MiniWS()
        self._id = 0
        self._min_interval = min_interval
        self._last_send = 0.0
        self.on_notify = None

    def connect(self, host, port, path):
        self.ws.connect(host, port, path)

    def close(self):
        self.ws.close()

    def _next_id(self):
        self._id += 1
        return self._id

    def _throttle(self):
        wait = self._min_interval - (time.monotonic() - self._last_send)
        if wait > 0:
            time.sleep(wait)

    def _send(self, method, params, rid):
        self._throttle()
        msg = {"jsonrpc": "2.0", "id": rid, "method": method}
        if params is not None:
            msg["params"] = params
        self.ws.send_text(json.dumps(msg))
        self._last_send = time.monotonic()
        log.d("-> #%d %s %s", rid, method, params if params is not None else "")

    def call(self, method, params=None, timeout=10.0):
        rid = self._next_id()
        self._send(method, params, rid)
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise WSError("timeout waiting for response to %s" % method)
            if not self.ws.readable(min(remaining, 0.5)):
                continue
            text = self.ws.recv_text()
            if text is None:
                continue
            obj = json.loads(text)
            mid = obj.get("id")
            if mid == rid:
                err = obj.get("error")
                if err:
                    raise RPCError(err.get("code"), err.get("message"), err.get("data"))
                log.d("<- #%d %s ok", rid, method)
                return obj.get("result")
            if mid is None:
                self._dispatch(obj)
            else:
                log.d("stray response id=%r (waiting #%d)", mid, rid)

    def pump(self, timeout=0.0):
        while self.ws.readable(timeout):
            text = self.ws.recv_text()
            if text is not None:
                obj = json.loads(text)
                if obj.get("id") is None:
                    self._dispatch(obj)
            timeout = 0.0

    def _dispatch(self, obj):
        method = obj.get("method")
        if method and self.on_notify:
            try:
                self.on_notify(method, obj.get("params"))
            except Exception as ex:
                log.e("notify handler error: %r", ex)
