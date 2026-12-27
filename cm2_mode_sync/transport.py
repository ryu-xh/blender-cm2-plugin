import base64
import hashlib
import os
import select
import socket
import struct

from . import log
from .const import WS_TIMEOUT

_WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

OP_TEXT = 0x1
OP_CLOSE = 0x8
OP_PING = 0x9
OP_PONG = 0xA


class WSError(Exception):
    """연결 오류"""


class WSClosed(WSError):
    """웹소켓 닫혔음"""


class MiniWS:
    def __init__(self, timeout=WS_TIMEOUT):
        self._sock = None
        self._buf = bytearray()
        self._timeout = timeout

    def connect(self, host, port, path):
        try:
            sock = socket.create_connection((host, port), timeout=self._timeout)
        except OSError as ex:
            raise WSError("could not reach Input at %s:%d (%s)" % (host, port, ex))
        sock.settimeout(self._timeout)

        key = base64.b64encode(os.urandom(16)).decode("ascii")
        request = (
            "GET %s HTTP/1.1\r\n"
            "Host: %s:%d\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            "Sec-WebSocket-Key: %s\r\n"
            "Sec-WebSocket-Version: 13\r\n"
            "\r\n"
        ) % (path, host, port, key)
        try:
            sock.sendall(request.encode("ascii"))
            head = self._read_handshake(sock)
        except OSError as ex:
            sock.close()
            raise WSError("handshake I/O failed: %s" % ex)

        status_line = head.split("\r\n", 1)[0]
        if "101" not in status_line:
            sock.close()
            raise WSError("handshake failed: %s" % status_line)
        expected = base64.b64encode(
            hashlib.sha1((key + _WS_GUID).encode("ascii")).digest()
        ).decode("ascii")
        if expected.lower() not in head.lower():
            sock.close()
            raise WSError("handshake failed: bad Sec-WebSocket-Accept")

        self._sock = sock
        log.d("MiniWS connected to %s:%d%s", host, port, path)

    def _read_handshake(self, sock):
        data = bytearray()
        while b"\r\n\r\n" not in data:
            chunk = sock.recv(1024)
            if not chunk:
                raise WSError("connection closed during handshake")
            data.extend(chunk)
            if len(data) > 16384:
                raise WSError("handshake response too large")
        head, _, rest = bytes(data).partition(b"\r\n\r\n")
        self._buf.extend(rest)
        return head.decode("latin-1")

    def readable(self, timeout=0.0):
        if self._buf:
            return True
        if self._sock is None:
            return False
        ready, _, _ = select.select([self._sock], [], [], timeout)
        return bool(ready)

    def send_text(self, text):
        if self._sock is None:
            raise WSClosed("not connected")
        self._send_frame(OP_TEXT, text.encode("utf-8"))

    def _send_frame(self, opcode, payload):
        header = bytearray([0x80 | opcode])
        n = len(payload)
        mask_bit = 0x80
        if n < 126:
            header.append(mask_bit | n)
        elif n < 65536:
            header.append(mask_bit | 126)
            header.extend(struct.pack("!H", n))
        else:
            header.append(mask_bit | 127)
            header.extend(struct.pack("!Q", n))
        mask = os.urandom(4)
        header.extend(mask)
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
        try:
            self._sock.sendall(bytes(header) + masked)
        except OSError as ex:
            raise WSClosed(str(ex))

    def recv_text(self):
        opcode, payload = self._recv_frame()
        if opcode == OP_TEXT:
            return payload.decode("utf-8", "replace")
        if opcode == OP_PING:
            self._send_frame(OP_PONG, payload)
            return None
        if opcode == OP_PONG:
            return None
        if opcode == OP_CLOSE:
            self.close()
            raise WSClosed("server sent close frame")
        log.d("ignoring frame opcode=%#x len=%d", opcode, len(payload))
        return None

    def _recv_frame(self):
        b0 = self._recv_exact(1)[0]
        opcode = b0 & 0x0F
        b1 = self._recv_exact(1)[0]
        masked = b1 & 0x80
        length = b1 & 0x7F
        if length == 126:
            length = struct.unpack("!H", self._recv_exact(2))[0]
        elif length == 127:
            length = struct.unpack("!Q", self._recv_exact(8))[0]
        mask = self._recv_exact(4) if masked else None
        payload = self._recv_exact(length) if length else b""
        if mask is not None:
            payload = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
        return opcode, payload

    def _recv_exact(self, n):
        while len(self._buf) < n:
            try:
                chunk = self._sock.recv(4096)
            except socket.timeout:
                raise WSError("recv timeout")
            except OSError as ex:
                raise WSClosed(str(ex))
            if not chunk:
                raise WSClosed("connection closed by peer")
            self._buf.extend(chunk)
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def close(self):
        if self._sock is None:
            return
        try:
            self._send_frame(OP_CLOSE, b"")
        except Exception:
            pass
        try:
            self._sock.close()
        except Exception:
            pass
        self._sock = None
        self._buf = bytearray()
