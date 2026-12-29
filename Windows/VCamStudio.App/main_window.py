"""Main Dark-Theme Window for Windows VCam Studio."""

from datetime import datetime
from PyQt5.QtWidgets import (
    QHBoxLayout,
    QListWidget,
    QMainWindow,
    QStackedWidget,
    QTextEdit,
    QWidget,
)

from .panels import (
    DashboardPanel,
    DeviceManagerPanel,
    FileTransferPanel,
    MirrorRemotePanel,
    VirtualCamMediaPanel,
)


class VCamStudioMainWindow(QMainWindow):
    """Central desktop UI integrating all Windows VCam Studio engines."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Windows VCam Studio + iPhone Remote Control")
        self.resize(1180, 760)
        self._apply_dark_theme()

        container = QWidget()
        root = QHBoxLayout(container)
        root.setContentsMargins(8, 8, 8, 8)

        self.nav_list = QListWidget()
        self.nav_list.setFixedWidth(210)
        self.nav_list.addItems([
            "1. Dashboard",
            "2. Device Manager",
            "3. Mirror & Remote",
            "4. Virtual Cam & Media",
            "5. File Transfer & Drop",
            "6. Event Logs",
        ])

        self.stack = QStackedWidget()
        self.dashboard_panel = DashboardPanel()
        self.device_panel = DeviceManagerPanel()
        self.mirror_panel = MirrorRemotePanel()
        self.vcam_panel = VirtualCamMediaPanel()
        self.file_panel = FileTransferPanel()
        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)

        self.stack.addWidget(self.dashboard_panel)
        self.stack.addWidget(self.device_panel)
        self.stack.addWidget(self.mirror_panel)
        self.stack.addWidget(self.vcam_panel)
        self.stack.addWidget(self.file_panel)
        self.stack.addWidget(self.log_view)

        self.nav_list.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.nav_list.setCurrentRow(0)

        root.addWidget(self.nav_list)
        root.addWidget(self.stack, stretch=1)
        self.setCentralWidget(container)

        # Wire cross-panel signals
        self.device_panel.device_detected.connect(self._on_device_detected)
        self.mirror_panel.stats_updated.connect(self._on_mirror_stats)
        for p in (self.device_panel, self.mirror_panel, self.vcam_panel, self.file_panel):
            p.log_message.connect(self.append_log)

    def append_log(self, text: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_view.append(f"[{ts}] {text}")

    def _on_device_detected(self, dev) -> None:
        if dev is None:
            self.dashboard_panel.lbl_device.setText("Chưa kết nối")
            self.dashboard_panel.lbl_ios.setText("N/A")
            self.mirror_panel.set_device_udid(None)
            self.file_panel.set_device_udid(None)
            return
        self.dashboard_panel.lbl_device.setText(f"{dev.device_name} ({dev.product_type})")
        self.dashboard_panel.lbl_ios.setText(f"iOS {dev.product_version} ({dev.cpu_architecture})")
        self.dashboard_panel.lbl_transport.setText("USB Lightning (usbmuxd)")
        self.mirror_panel.set_device_udid(dev.udid)
        self.file_panel.set_device_udid(dev.udid)

    def _on_mirror_stats(self, stats) -> None:
        self.dashboard_panel.lbl_transport.setText(stats.transport_label)
        self.dashboard_panel.lbl_fps.setText(f"{stats.fps:.1f} FPS")
        self.dashboard_panel.lbl_latency.setText(f"{stats.latency_ms:.1f} ms")
        self.dashboard_panel.lbl_drops.setText(str(stats.frame_drops))

    def closeEvent(self, event) -> None:  # noqa: N802
        self.mirror_panel.receiver.stop()
        self.file_panel.local_drop.stop()
        if self.vcam_panel.overlay is not None:
            self.vcam_panel.overlay.close()
        super().closeEvent(event)

    def _apply_dark_theme(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow, QWidget { background-color: #0f172a; color: #e2e8f0; font-size: 13px; }
            QListWidget { background-color: #1e293b; border: 1px solid #334155; border-radius: 6px; padding: 6px; }
            QListWidget::item { padding: 10px; border-radius: 4px; }
            QListWidget::item:selected { background-color: #2563eb; color: white; }
            QPushButton { background-color: #1d4ed8; color: white; border: none; padding: 8px 12px; border-radius: 6px; }
            QPushButton:hover { background-color: #2563eb; }
            QPushButton:checked { background-color: #059669; }
            QGroupBox { border: 1px solid #334155; border-radius: 6px; margin-top: 10px; padding-top: 10px; font-weight: bold; }
            QLineEdit, QTextEdit, QComboBox, QSpinBox { background-color: #1e293b; border: 1px solid #334155; border-radius: 4px; padding: 5px; }
            """
        )
