"""Phase 2 CLI/GUI viewer for real-time iPhone Screen Mirroring."""

import argparse
import logging
import sys
from pathlib import Path

from PyQt5.QtCore import Qt, pyqtSignal, QObject
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import QApplication, QLabel, QMainWindow, QStatusBar, QVBoxLayout, QWidget
import numpy as np

WINDOWS_DIR = Path(__file__).resolve().parent
if str(WINDOWS_DIR) not in sys.path:
    sys.path.insert(0, str(WINDOWS_DIR))

from DeviceManager import UsbDeviceDetector  # noqa: E402
from ScreenMirroring import MirrorReceiver, MirrorStats  # noqa: E402


class _Bridge(QObject):
    frame_ready = pyqtSignal(object, object)
    status_changed = pyqtSignal(str)


class MirrorWindow(QMainWindow):
    """Dark-themed PyQt5 window keeping iPhone aspect ratio and showing live telemetry."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Windows VCam Studio - Phase 2 Screen Mirroring")
        self.resize(460, 820)
        self.setStyleSheet("background-color: #12141a; color: #e6e9ef;")

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(8, 8, 8, 8)

        self._video_label = QLabel("Đang chờ tín hiệu màn hình từ iPhone...")
        self._video_label.setAlignment(Qt.AlignCenter)
        self._video_label.setStyleSheet("border: 1px solid #2b3040; border-radius: 6px;")
        layout.addWidget(self._video_label, stretch=1)
        self.setCentralWidget(central)

        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)

        self._last_pixmap: QPixmap | None = None
        self.bridge = _Bridge()
        self.bridge.frame_ready.connect(self._on_frame_ui)
        self.bridge.status_changed.connect(self._status_bar.showMessage)

    def _on_frame_ui(self, rgb: np.ndarray, stats: MirrorStats) -> None:
        h, w, ch = rgb.shape
        qimg = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888).copy()
        self._last_pixmap = QPixmap.fromImage(qimg)
        self._render_scaled()
        self._status_bar.showMessage(
            f"{stats.transport_label} | {stats.width}x{stats.height} | "
            f"FPS: {stats.fps:.1f} | Latency: {stats.latency_ms:.1f} ms | "
            f"Drops: {stats.frame_drops}"
        )

    def _render_scaled(self) -> None:
        if self._last_pixmap is None:
            return
        scaled = self._last_pixmap.scaled(
            self._video_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        self._video_label.setPixmap(scaled)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._render_scaled()


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase 2 - iPhone Screen Mirroring Viewer")
    parser.add_argument("--usb", action="store_true", help="Kết nối tới iPhone qua USB usbmuxd")
    parser.add_argument("--udid", type=str, default=None, help="UDID iPhone (tự chọn nếu bỏ trống)")
    parser.add_argument("--port", type=int, default=9500, help="Port TCP nhận/kết nối (mặc định 9500)")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)
    app = QApplication(sys.argv)
    win = MirrorWindow()

    receiver = MirrorReceiver(
        on_frame=lambda rgb, st: win.bridge.frame_ready.emit(rgb, st),
        on_status=lambda msg: win.bridge.status_changed.emit(msg),
    )

    if args.usb:
        udid = args.udid
        if not udid:
            devices = UsbDeviceDetector().list_usb_devices()
            if not devices:
                print("[ERROR] Không tìm thấy iPhone qua USB.", file=sys.stderr)
                return 1
            udid = devices[0].udid
        receiver.start_usb_client(udid=udid, remote_port=args.port)
    else:
        receiver.start_tcp_server(host="0.0.0.0", port=args.port)

    win.show()
    exit_code = app.exec_()
    receiver.stop()
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
