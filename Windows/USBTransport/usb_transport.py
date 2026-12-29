"""USB transport over Apple usbmuxd TCP port forwarding."""

import logging
import socket
from typing import Optional

from DeviceManager.device_detector import run_async

from .base_transport import BaseTransport, TransportState, TransportStatus

logger = logging.getLogger(__name__)


class UsbTransport(BaseTransport):
    """Bidirectional TCP tunnel to an iOS device port via usbmuxd."""

    def __init__(self, udid: str, remote_port: int, connect_timeout: float = 5.0) -> None:
        self.udid = udid
        self.remote_port = remote_port
        self.connect_timeout = connect_timeout
        self._sock: Optional[socket.socket] = None
        self._state = TransportState.DISCONNECTED
        self._last_error: Optional[str] = None
        self._bytes_sent = 0
        self._bytes_received = 0

    def connect(self) -> bool:
        """Connect to the target port on the iPhone via usbmuxd."""
        return run_async(self._connect_async())

    async def _connect_async(self) -> bool:
        from pymobiledevice3 import usbmux

        self.disconnect()
        self._state = TransportState.CONNECTING
        self._last_error = None

        try:
            mux_devices = await usbmux.list_devices()
            target = next(
                (
                    d
                    for d in mux_devices
                    if d.serial == self.udid and str(getattr(d, "connection_type", "")).upper() == "USB"
                ),
                None,
            )
            if target is None:
                raise ConnectionError(f"Không tìm thấy thiết bị USB với UDID {self.udid}")

            sock = await target.connect(self.remote_port)
            sock.settimeout(self.connect_timeout)
            try:
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            except OSError:
                pass

            self._sock = sock
            self._state = TransportState.CONNECTED
            logger.info("Đã mở kênh USB usbmuxd tới %s:%d", self.udid, self.remote_port)
            return True
        except Exception as exc:
            self._state = TransportState.ERROR
            self._last_error = f"{type(exc).__name__}: {exc}"
            logger.error("Kết nối USB tới %s:%d thất bại: %s", self.udid, self.remote_port, self._last_error)
            return False

    def disconnect(self) -> None:
        """Close the usbmuxd socket if open."""
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            finally:
                self._sock = None
        self._state = TransportState.DISCONNECTED

    def send(self, data: bytes) -> int:
        """Send all bytes over the usbmuxd socket."""
        if self._sock is None or self._state != TransportState.CONNECTED:
            raise ConnectionError("UsbTransport chưa kết nối.")
        try:
            self._sock.sendall(data)
            sent = len(data)
            self._bytes_sent += sent
            return sent
        except OSError as exc:
            self._state = TransportState.ERROR
            self._last_error = str(exc)
            raise ConnectionError(f"Lỗi gửi dữ liệu USB: {exc}") from exc

    def receive(self, num_bytes: int, timeout: Optional[float] = None) -> bytes:
        """Receive up to num_bytes from the usbmuxd socket."""
        if self._sock is None or self._state != TransportState.CONNECTED:
            raise ConnectionError("UsbTransport chưa kết nối.")
        old_timeout = self._sock.gettimeout()
        try:
            if timeout is not None:
                self._sock.settimeout(timeout)
            chunk = self._sock.recv(num_bytes)
            if not chunk:
                self._state = TransportState.DISCONNECTED
                raise ConnectionError("Kênh USB đã bị đóng từ phía iPhone.")
            self._bytes_received += len(chunk)
            return chunk
        except socket.timeout:
            return b""
        except OSError as exc:
            self._state = TransportState.ERROR
            self._last_error = str(exc)
            raise ConnectionError(f"Lỗi nhận dữ liệu USB: {exc}") from exc
        finally:
            if self._sock is not None:
                try:
                    self._sock.settimeout(old_timeout)
                except OSError:
                    pass

    def get_status(self) -> TransportStatus:
        """Return current USB transport status."""
        return TransportStatus(
            transport_name="USB (usbmuxd)",
            state=self._state,
            target_id=self.udid,
            target_port=self.remote_port,
            last_error=self._last_error,
            bytes_sent=self._bytes_sent,
            bytes_received=self._bytes_received,
        )

    def reconnect(self) -> bool:
        """Reconnect to the iPhone over usbmuxd."""
        self._state = TransportState.RECONNECTING
        self.disconnect()
        return self.connect()
