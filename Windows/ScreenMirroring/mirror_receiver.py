"""Real-time iPhone screen mirroring receiver with bounded queue and telemetry."""

from collections import deque
from dataclasses import dataclass
import logging
import queue
import socket
import threading
import time
from typing import Callable, Optional

import cv2
import numpy as np

from Protocol import HEADER_SIZE, MessageType, Packet, decode_header, encode_packet
from USBTransport import UsbTransport

logger = logging.getLogger(__name__)


@dataclass
class MirrorStats:
    """Live performance metrics for screen mirroring."""

    fps: float = 0.0
    latency_ms: float = 0.0
    frame_drops: int = 0
    total_frames: int = 0
    width: int = 0
    height: int = 0
    connected: bool = False
    transport_label: str = "Disconnected"


def recv_exact(sock: socket.socket, n: int) -> bytes:
    """Read exactly n bytes from a socket or raise ConnectionError on EOF."""
    chunks = bytearray()
    while len(chunks) < n:
        part = sock.recv(n - len(chunks))
        if not part:
            raise ConnectionError("Kết nối socket đã đóng.")
        chunks.extend(part)
    return bytes(chunks)


def read_packet_from_socket(sock: socket.socket) -> Packet:
    """Read and parse one framed Packet from a TCP socket."""
    header = recv_exact(sock, HEADER_SIZE)
    version, msg_type, payload_len, msg_id, session_id, ts = decode_header(header)
    payload = recv_exact(sock, payload_len) if payload_len > 0 else b""
    return Packet(
        msg_type=msg_type,
        message_id=msg_id,
        session_id=session_id,
        timestamp=ts,
        payload=payload,
        version=version,
    )


def decode_frame_payload(payload: bytes) -> Optional[np.ndarray]:
    """Decode compressed JPEG/PNG bytes into an RGB numpy array."""
    if not payload:
        return None
    buf = np.frombuffer(payload, dtype=np.uint8)
    bgr = cv2.imdecode(buf, cv2.IMREAD_COLOR)
    if bgr is None:
        return None
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


class MirrorReceiver:
    """Receives mirrored iPhone frames over TCP (LAN or USB usbmuxd) with bounded queue."""

    def __init__(
        self,
        on_frame: Callable[[np.ndarray, MirrorStats], None],
        on_status: Optional[Callable[[str], None]] = None,
        max_queue_size: int = 2,
    ) -> None:
        self._on_frame = on_frame
        self._on_status = on_status
        self._frame_queue: queue.Queue[tuple[bytes, float]] = queue.Queue(maxsize=max_queue_size)
        self._stop_event = threading.Event()
        self._net_thread: Optional[threading.Thread] = None
        self._decode_thread: Optional[threading.Thread] = None
        self._server_sock: Optional[socket.socket] = None
        self._usb_transport: Optional[UsbTransport] = None
        self._stats = MirrorStats()
        self._fps_timestamps: deque[float] = deque(maxlen=60)

    def start_tcp_server(self, host: str = "0.0.0.0", port: int = 9500) -> None:
        """Listen for an incoming connection from iPhone BroadcastExtension / Receiver."""
        self.stop()
        self._stop_event.clear()
        self._stats = MirrorStats(transport_label=f"TCP Listen {host}:{port}")
        self._net_thread = threading.Thread(
            target=self._run_tcp_server, args=(host, port), daemon=True
        )
        self._decode_thread = threading.Thread(target=self._run_decoder, daemon=True)
        self._decode_thread.start()
        self._net_thread.start()

    def start_usb_client(self, udid: str, remote_port: int = 9500) -> None:
        """Connect to a TCP server running on the iPhone via usbmuxd USB forwarding."""
        self.stop()
        self._stop_event.clear()
        self._stats = MirrorStats(transport_label=f"USB usbmuxd -> {udid[:8]}:{remote_port}")
        self._net_thread = threading.Thread(
            target=self._run_usb_client, args=(udid, remote_port), daemon=True
        )
        self._decode_thread = threading.Thread(target=self._run_decoder, daemon=True)
        self._decode_thread.start()
        self._net_thread.start()

    def stop(self) -> None:
        """Stop receiver threads and close sockets cleanly."""
        self._stop_event.set()
        if self._server_sock is not None:
            try:
                self._server_sock.close()
            except OSError:
                pass
            self._server_sock = None
        if self._usb_transport is not None:
            self._usb_transport.disconnect()
            self._usb_transport = None
        if self._net_thread is not None and self._net_thread.is_alive():
            self._net_thread.join(timeout=1.5)
        if self._decode_thread is not None and self._decode_thread.is_alive():
            self._decode_thread.join(timeout=1.5)

    def _emit_status(self, msg: str) -> None:
        if self._on_status is not None:
            self._on_status(msg)

    def _enqueue_frame(self, payload: bytes, sent_ts: float) -> None:
        """Keep queue bounded by dropping oldest frame when full."""
        if self._frame_queue.full():
            try:
                self._frame_queue.get_nowait()
                self._stats.frame_drops += 1
            except queue.Empty:
                pass
        try:
            self._frame_queue.put_nowait((payload, sent_ts))
        except queue.Full:
            self._stats.frame_drops += 1

    def _handle_socket_loop(self, sock: socket.socket) -> None:
        sock.settimeout(5.0)
        try:
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except OSError:
            pass

        self._stats.connected = True
        self._emit_status(f"Đã kết nối ({self._stats.transport_label})")

        while not self._stop_event.is_set():
            try:
                pkt = read_packet_from_socket(sock)
            except socket.timeout:
                try:
                    sock.sendall(encode_packet(MessageType.HEARTBEAT))
                except OSError:
                    break
                continue
            except Exception as exc:
                logger.info("Ngắt luồng socket: %s", exc)
                break

            if pkt.msg_type == MessageType.FRAME:
                self._enqueue_frame(pkt.payload, pkt.timestamp)
            elif pkt.msg_type == MessageType.PING:
                try:
                    sock.sendall(encode_packet(MessageType.PONG, message_id=pkt.message_id))
                except OSError:
                    break
            elif pkt.msg_type == MessageType.DISCONNECT:
                break

        self._stats.connected = False
        self._emit_status("Mất kết nối từ iPhone, đang chờ kết nối lại...")

    def _run_tcp_server(self, host: str, port: int) -> None:
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((host, port))
        srv.listen(1)
        srv.settimeout(1.0)
        self._server_sock = srv
        self._emit_status(f"Đang lắng nghe trên {host}:{port}...")

        while not self._stop_event.is_set():
            try:
                client, addr = srv.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            self._emit_status(f"Nhận kết nối từ {addr[0]}:{addr[1]}")
            try:
                self._handle_socket_loop(client)
            finally:
                try:
                    client.close()
                except OSError:
                    pass

    def _run_usb_client(self, udid: str, remote_port: int) -> None:
        transport = UsbTransport(udid=udid, remote_port=remote_port, connect_timeout=5.0)
        self._usb_transport = transport

        while not self._stop_event.is_set():
            self._emit_status(f"Đang kết nối USB usbmuxd tới {udid[:8]}:{remote_port}...")
            if transport.connect() and transport._sock is not None:
                self._handle_socket_loop(transport._sock)
            transport.disconnect()
            if not self._stop_event.is_set():
                time.sleep(1.5)

    def _run_decoder(self) -> None:
        while not self._stop_event.is_set():
            try:
                payload, sent_ts = self._frame_queue.get(timeout=0.2)
            except queue.Empty:
                continue

            rgb = decode_frame_payload(payload)
            if rgb is None:
                self._stats.frame_drops += 1
                continue

            now = time.time()
            self._fps_timestamps.append(now)
            self._stats.total_frames += 1
            self._stats.height, self._stats.width = rgb.shape[:2]
            if sent_ts > 0:
                self._stats.latency_ms = max(0.0, (now - sent_ts) * 1000.0)
            if len(self._fps_timestamps) >= 2:
                span = self._fps_timestamps[-1] - self._fps_timestamps[0]
                if span > 0:
                    self._stats.fps = (len(self._fps_timestamps) - 1) / span

            self._on_frame(rgb, self._stats)
