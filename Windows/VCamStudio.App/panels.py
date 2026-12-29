"""Modular UI panels for Windows VCam Studio."""

from pathlib import Path
from typing import Optional

import cv2
import numpy as np
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QSpinBox,
    QStyle,
    QTextEdit,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from DeviceManager import UsbDeviceDetector
from FileTransfer import LocalDropServer, UsbAfcFileTransfer, UsbSftpTransfer
from FrameProcessing import FrameProcessor, ProcessingConfig
from MediaSource import MediaSourceEngine
from RemoteControl import ControlMode, RemoteControlEngine, map_widget_to_normalized
from ScreenCapture import CaptureRegion, RegionSelectionOverlay, ScreenCaptureEngine
from ScreenMirroring import MirrorReceiver, MirrorStats


def np_rgb_to_pixmap(rgb: np.ndarray, target_size) -> QPixmap:
    """Convert an RGB numpy array into a scaled QPixmap keeping aspect ratio."""
    h, w, ch = rgb.shape
    qimg = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888).copy()
    return QPixmap.fromImage(qimg).scaled(
        target_size, Qt.KeepAspectRatio, Qt.SmoothTransformation
    )


class DashboardPanel(QWidget):
    """Overview panel showing iPhone connection, transport, and live telemetry."""

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        title = QLabel("Tổng quan hệ thống (Dashboard)")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #38bdf8;")
        layout.addWidget(title)

        box = QGroupBox("Trạng thái kết nối & Hiệu năng")
        form = QFormLayout(box)
        self.lbl_device = QLabel("Chưa kết nối")
        self.lbl_ios = QLabel("N/A")
        self.lbl_transport = QLabel("Chưa chọn")
        self.lbl_fps = QLabel("0.0 FPS")
        self.lbl_latency = QLabel("0.0 ms")
        self.lbl_drops = QLabel("0")

        form.addRow("Thiết bị iPhone:", self.lbl_device)
        form.addRow("iOS / Arch:", self.lbl_ios)
        form.addRow("Transport hiện tại:", self.lbl_transport)
        form.addRow("Mirroring FPS:", self.lbl_fps)
        form.addRow("Độ trễ (Latency):", self.lbl_latency)
        form.addRow("Frame Drops:", self.lbl_drops)
        layout.addWidget(box)
        layout.addStretch(1)


class DeviceManagerPanel(QWidget):
    """USB device scanner, pairing trigger, and device info viewer."""

    device_detected = pyqtSignal(object)
    log_message = pyqtSignal(str)

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)

        header = QHBoxLayout()
        btn_scan = QPushButton("Quét iPhone USB")
        btn_pair = QPushButton("Gửi yêu cầu Pair / Trust")
        btn_scan.clicked.connect(lambda: self.scan(autopair=False))
        btn_pair.clicked.connect(lambda: self.scan(autopair=True))
        header.addWidget(btn_scan)
        header.addWidget(btn_pair)
        header.addStretch(1)
        layout.addLayout(header)

        self.info_text = QTextEdit()
        self.info_text.setReadOnly(True)
        self.info_text.setPlaceholderText("Nhấn 'Quét iPhone USB' để kiểm tra kết nối Lightning...")
        layout.addWidget(self.info_text)

    def scan(self, autopair: bool = False) -> None:
        try:
            devices = UsbDeviceDetector(autopair=autopair).list_usb_devices()
        except Exception as exc:
            self.info_text.setPlainText(f"[LỖI] {exc}")
            self.log_message.emit(f"Device scan error: {exc}")
            return

        if not devices:
            self.info_text.setPlainText("Không tìm thấy iPhone nào qua cáp Lightning.")
            self.device_detected.emit(None)
            return

        dev = devices[0]
        self.device_detected.emit(dev)
        probes = ", ".join(f"{k}={'OK' if v else 'NO'}" for k, v in dev.usb_service_probes.items())
        self.info_text.setPlainText(
            f"UDID: {dev.udid}\n"
            f"Tên thiết bị: {dev.device_name}\n"
            f"Model: {dev.product_type} ({dev.hardware_model})\n"
            f"iOS: {dev.product_version} (Build {dev.build_version})\n"
            f"Kiến trúc: {dev.cpu_architecture}\n"
            f"Pairing: {dev.pairing_status.value} - {dev.pairing_detail}\n"
            f"Services: {probes}"
        )
        self.log_message.emit(f"Phát hiện {dev.product_type} (iOS {dev.product_version}) - {dev.pairing_status.value}")


class _InteractiveMirrorLabel(QLabel):
    """QLabel capturing mouse press/release for RemoteControlEngine."""

    def __init__(self, rc_engine: RemoteControlEngine, log_cb) -> None:
        super().__init__("Chưa có tín hiệu Screen Mirroring từ iPhone")
        self._rc = rc_engine
        self._log = log_cb
        self.video_w = 0
        self.video_h = 0
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(280, 480)
        self.setStyleSheet("border: 1px solid #334155; border-radius: 8px; background: #0b0f17;")

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton and self.video_w > 0:
            pt = map_widget_to_normalized(
                event.x(), event.y(), self.width(), self.height(), self.video_w, self.video_h
            )
            if pt is not None:
                self._rc.on_mouse_press(pt)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton and self.video_w > 0:
            pt = map_widget_to_normalized(
                event.x(), event.y(), self.width(), self.height(), self.video_w, self.video_h
            )
            if pt is not None:
                pkt = self._rc.on_mouse_release(pt)
                if pkt is not None:
                    self._log(f"RemoteControl gửi gesture tại ({pt.x}, {pt.y})")


class MirrorRemotePanel(QWidget):
    """Combined Screen Mirroring viewer and Remote Control panel."""

    stats_updated = pyqtSignal(object)
    log_message = pyqtSignal(str)
    _frame_sig = pyqtSignal(object, object)

    def __init__(self) -> None:
        super().__init__()
        self.rc_engine = RemoteControlEngine(mode=ControlMode.VIEW_ONLY)
        self.receiver = MirrorReceiver(
            on_frame=lambda rgb, st: self._frame_sig.emit(rgb, st),
            on_status=lambda msg: self.log_message.emit(msg),
        )
        self._frame_sig.connect(self._on_frame)
        self._current_udid: Optional[str] = None

        root = QHBoxLayout(self)
        self.mirror_view = _InteractiveMirrorLabel(self.rc_engine, self.log_message.emit)
        root.addWidget(self.mirror_view, stretch=3)

        controls = QVBoxLayout()
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1024, 65535)
        self.port_spin.setValue(9500)

        btn_usb = QPushButton("Kết nối Mirror USB (usbmuxd)")
        btn_tcp = QPushButton("Mở Server Mirror LAN")
        btn_stop = QPushButton("Ngắt Mirror")
        btn_usb.clicked.connect(self._start_usb)
        btn_tcp.clicked.connect(self._start_tcp)
        btn_stop.clicked.connect(self.receiver.stop)

        self.chk_view_only = QCheckBox("Chế độ View Only (Khóa thao tác)")
        self.chk_view_only.setChecked(True)
        self.chk_view_only.toggled.connect(self._toggle_view_only)

        self.txt_input = QLineEdit()
        self.txt_input.setPlaceholderText("Nhập văn bản gửi sang iPhone...")
        btn_send_txt = QPushButton("Gửi Text")
        btn_send_txt.clicked.connect(self._send_text)

        btn_home = QPushButton("Home")
        btn_switcher = QPushButton("App Switcher")
        btn_emergency = QPushButton("NGẮT KHẨN CẤP (LOCK)")
        btn_emergency.setStyleSheet("background-color: #b91c1c; color: white; font-weight: bold;")
        btn_home.clicked.connect(lambda: self._send_nav("HOME"))
        btn_switcher.clicked.connect(lambda: self._send_nav("APP_SWITCHER"))
        btn_emergency.clicked.connect(self._emergency_stop)

        controls.addWidget(QLabel("Port Mirror:"))
        controls.addWidget(self.port_spin)
        controls.addWidget(btn_usb)
        controls.addWidget(btn_tcp)
        controls.addWidget(btn_stop)
        controls.addSpacing(12)
        controls.addWidget(self.chk_view_only)
        controls.addWidget(self.txt_input)
        controls.addWidget(btn_send_txt)
        controls.addWidget(btn_home)
        controls.addWidget(btn_switcher)
        controls.addSpacing(12)
        controls.addWidget(btn_emergency)
        controls.addStretch(1)
        root.addLayout(controls, stretch=1)

    def set_device_udid(self, udid: Optional[str]) -> None:
        self._current_udid = udid

    def _start_usb(self) -> None:
        if not self._current_udid:
            devs = UsbDeviceDetector().list_usb_devices()
            if not devs:
                self.log_message.emit("Chưa phát hiện iPhone qua USB để kết nối Mirror.")
                return
            self._current_udid = devs[0].udid
        self.receiver.start_usb_client(self._current_udid, self.port_spin.value())

    def _start_tcp(self) -> None:
        self.receiver.start_tcp_server("0.0.0.0", self.port_spin.value())

    def _toggle_view_only(self, checked: bool) -> None:
        if checked:
            self.rc_engine.mode = ControlMode.VIEW_ONLY
        else:
            self.rc_engine.reset_emergency_stop(ControlMode.REMOTE_CONTROL)

    def _send_text(self) -> None:
        txt = self.txt_input.text()
        if txt and self.rc_engine.send_text(txt):
            self.log_message.emit(f"Đã tạo lệnh gửi text: {txt}")
            self.txt_input.clear()

    def _send_nav(self, cmd: str) -> None:
        if self.rc_engine.send_navigation(cmd):
            self.log_message.emit(f"Đã tạo lệnh điều hướng: {cmd}")

    def _emergency_stop(self) -> None:
        self.rc_engine.emergency_stop()
        self.chk_view_only.setChecked(True)
        self.log_message.emit("ĐÃ KÍCH HOẠT NGẮT ĐIỀU KHIỂN KHẨN CẤP!")

    def _on_frame(self, rgb: np.ndarray, stats: MirrorStats) -> None:
        self.mirror_view.video_w = stats.width
        self.mirror_view.video_h = stats.height
        self.mirror_view.setPixmap(np_rgb_to_pixmap(rgb, self.mirror_view.size()))
        self.stats_updated.emit(stats)


class VirtualCamMediaPanel(QWidget):
    """Source selector (Full Screen / Window / Region / Image / Video) + Live Preview."""

    log_message = pyqtSignal(str)

    def __init__(self) -> None:
        super().__init__()
        self.media = MediaSourceEngine()
        self.processor = FrameProcessor(ProcessingConfig(target_width=640, target_height=480, target_fps=15))
        self.overlay: Optional[RegionSelectionOverlay] = None
        self._selected_region = CaptureRegion(200, 150, 640, 480)
        self._selected_hwnd: Optional[int] = None

        root = QHBoxLayout(self)
        self.preview_label = QLabel("Preview nguồn hình ảnh / video Windows")
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setMinimumSize(420, 320)
        self.preview_label.setStyleSheet("border: 1px solid #334155; border-radius: 8px; background: #0b0f17;")
        root.addWidget(self.preview_label, stretch=3)

        right = QVBoxLayout()
        self.source_combo = QComboBox()
        self.source_combo.addItems(["Toàn màn hình", "Vùng chọn (Region)", "Cửa sổ ứng dụng", "File Ảnh / Video"])
        right.addWidget(QLabel("Nguồn đầu vào:"))
        right.addWidget(self.source_combo)

        btn_region = QPushButton("Bật/Tắt Khung Chọn Vùng")
        btn_lock = QPushButton("Khóa / Mở Khóa Khung")
        btn_pick_file = QPushButton("Chọn Ảnh (PNG/JPG/BMP) / Video (MP4/MOV)")
        btn_refresh_win = QPushButton("Lấy danh sách cửa sổ")
        self.win_combo = QComboBox()

        btn_region.clicked.connect(self._toggle_overlay)
        btn_lock.clicked.connect(self._toggle_overlay_lock)
        btn_pick_file.clicked.connect(self._pick_media_file)
        btn_refresh_win.clicked.connect(self._refresh_windows)

        right.addWidget(btn_region)
        right.addWidget(btn_lock)
        right.addWidget(self.win_combo)
        right.addWidget(btn_refresh_win)
        right.addWidget(btn_pick_file)

        playback_row = QHBoxLayout()
        btn_play = QPushButton("Play")
        btn_pause = QPushButton("Pause")
        btn_play.clicked.connect(self.media.play)
        btn_pause.clicked.connect(self.media.pause)
        playback_row.addWidget(btn_play)
        playback_row.addWidget(btn_pause)
        right.addLayout(playback_row)

        self.chk_loop = QCheckBox("Lặp lại video (Loop)")
        self.chk_loop.setChecked(True)
        self.chk_loop.toggled.connect(lambda c: setattr(self.media, "loop", c))
        right.addWidget(self.chk_loop)

        self.rot_combo = QComboBox()
        self.rot_combo.addItems(["Xoay 0°", "Xoay 90°", "Xoay 180°", "Xoay 270°"])
        self.rot_combo.currentIndexChanged.connect(
            lambda idx: setattr(self.processor.config, "rotation_deg", idx * 90)
        )
        self.chk_flip_h = QCheckBox("Lật ngang (Flip H)")
        self.chk_flip_h.toggled.connect(
            lambda c: setattr(self.processor.config, "flip_horizontal", c)
        )
        right.addWidget(self.rot_combo)
        right.addWidget(self.chk_flip_h)

        self.fps_slider = QSlider(Qt.Horizontal)
        self.fps_slider.setRange(5, 30)
        self.fps_slider.setValue(15)
        self.lbl_fps_cfg = QLabel("FPS mục tiêu: 15")
        self.fps_slider.valueChanged.connect(self._on_fps_changed)
        right.addWidget(self.lbl_fps_cfg)
        right.addWidget(self.fps_slider)

        self.btn_preview = QPushButton("Bật Preview Nguồn")
        self.btn_preview.setCheckable(True)
        self.btn_preview.toggled.connect(self._toggle_preview)
        right.addWidget(self.btn_preview)
        right.addStretch(1)
        root.addLayout(right, stretch=1)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick_preview)

    def _on_fps_changed(self, val: int) -> None:
        self.processor.config.target_fps = val
        self.lbl_fps_cfg.setText(f"FPS mục tiêu: {val}")

    def _toggle_overlay(self) -> None:
        if self.overlay is None:
            self.overlay = RegionSelectionOverlay(self._selected_region)
            self.overlay.region_changed.connect(lambda r: setattr(self, "_selected_region", r))
        if self.overlay.isVisible():
            self.overlay.hide()
        else:
            self.overlay.show()
            self.source_combo.setCurrentIndex(1)

    def _toggle_overlay_lock(self) -> None:
        if self.overlay is not None:
            self.overlay.set_locked(not self.overlay.locked)

    def _refresh_windows(self) -> None:
        self.win_combo.clear()
        for w in ScreenCaptureEngine.list_windows():
            self.win_combo.addItem(w.title[:45], w.hwnd)

    def _pick_media_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn ảnh hoặc video",
            "",
            "Media (*.png *.jpg *.jpeg *.bmp *.mp4 *.mov)",
        )
        if path and self.media.load(path):
            self.source_combo.setCurrentIndex(3)
            self.log_message.emit(f"Đã nạp nguồn media: {Path(path).name}")

    def _toggle_preview(self, active: bool) -> None:
        if active:
            self.btn_preview.setText("Dừng Preview")
            self._timer.start(50)
        else:
            self.btn_preview.setText("Bật Preview Nguồn")
            self._timer.stop()

    def _tick_preview(self) -> None:
        mode = self.source_combo.currentIndex()
        rgb = None
        if mode == 0:
            rgb = ScreenCaptureEngine.capture_full_screen()
        elif mode == 1:
            rgb = ScreenCaptureEngine.capture_region(self._selected_region)
        elif mode == 2:
            hwnd = self.win_combo.currentData()
            if hwnd:
                rgb = ScreenCaptureEngine.capture_window(int(hwnd))
        elif mode == 3:
            rgb = self.media.next_frame()

        if rgb is not None:
            out = self.processor.transform_rgb(rgb)
            self.preview_label.setPixmap(np_rgb_to_pixmap(out, self.preview_label.size()))


def _format_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


class FileTransferPanel(QWidget):
    """Explorer-style USB SFTP ('On My iPhone'), USB AFC, and LocalDrop (AirDrop LAN)."""

    log_message = pyqtSignal(str)

    def __init__(self) -> None:
        super().__init__()
        self._udid: Optional[str] = None
        self._history: list[str] = []
        self._history_idx: int = -1
        base_dir = Path.home() / "VCamStudio_Share"
        self.local_drop = LocalDropServer(
            shared_dir=base_dir / "Shared_To_iPhone",
            received_dir=base_dir / "Received_From_iPhone",
            port=9600,
        )

        layout = QVBoxLayout(self)
        drop_box = QGroupBox("LocalDrop (Chia sẻ kiểu AirDrop qua Wi-Fi LAN)")
        drop_layout = QVBoxLayout(drop_box)
        self.lbl_drop_url = QLabel("Trạng thái: Đang tắt")
        btn_row = QHBoxLayout()
        btn_toggle_drop = QPushButton("Bật / Tắt LocalDrop")
        btn_add_share = QPushButton("Thêm file từ PC để gửi sang iPhone")
        btn_toggle_drop.setCheckable(True)
        btn_toggle_drop.toggled.connect(self._toggle_local_drop)
        btn_add_share.clicked.connect(self._add_file_to_share)
        btn_row.addWidget(btn_toggle_drop)
        btn_row.addWidget(btn_add_share)
        drop_layout.addWidget(self.lbl_drop_url)
        drop_layout.addLayout(btn_row)
        layout.addWidget(drop_box)

        usb_box = QGroupBox("Trình duyệt tệp iPhone qua cáp USB (Explorer)")
        usb_layout = QVBoxLayout(usb_box)

        auth_row = QHBoxLayout()
        self.usb_mode_combo = QComboBox()
        self.usb_mode_combo.addItems(["USB SFTP (OpenSSH - Toàn hệ thống)", "USB AFC (/DCIM)"])
        self.ssh_user = QLineEdit("mobile")
        self.ssh_user.setFixedWidth(90)
        self.ssh_pass = QLineEdit("alpine")
        self.ssh_pass.setEchoMode(QLineEdit.Password)
        self.ssh_pass.setFixedWidth(110)
        btn_find_files = QPushButton("Tìm 'Tệp > Trên iPhone'")
        btn_find_files.clicked.connect(self._find_on_my_iphone)
        auth_row.addWidget(self.usb_mode_combo)
        auth_row.addWidget(QLabel("User:"))
        auth_row.addWidget(self.ssh_user)
        auth_row.addWidget(QLabel("Pass:"))
        auth_row.addWidget(self.ssh_pass)
        auth_row.addWidget(btn_find_files)
        usb_layout.addLayout(auth_row)

        nav_row = QHBoxLayout()
        self.btn_back = QPushButton("←")
        self.btn_fwd = QPushButton("→")
        self.btn_up = QPushButton("↑")
        self.btn_back.setFixedWidth(36)
        self.btn_fwd.setFixedWidth(36)
        self.btn_up.setFixedWidth(36)
        self.btn_back.setEnabled(False)
        self.btn_fwd.setEnabled(False)
        self.btn_back.clicked.connect(self._go_back)
        self.btn_fwd.clicked.connect(self._go_forward)
        self.btn_up.clicked.connect(self._go_up_dir)

        self.remote_path = QLineEdit("/var/mobile")
        self.remote_path.returnPressed.connect(lambda: self._navigate_to(self.remote_path.text()))
        btn_refresh = QPushButton("Mở / Làm mới")
        btn_refresh.clicked.connect(lambda: self._navigate_to(self.remote_path.text()))
        nav_row.addWidget(self.btn_back)
        nav_row.addWidget(self.btn_fwd)
        nav_row.addWidget(self.btn_up)
        nav_row.addWidget(self.remote_path, stretch=1)
        nav_row.addWidget(btn_refresh)
        usb_layout.addLayout(nav_row)

        self.breadcrumb_layout = QHBoxLayout()
        self.breadcrumb_layout.setSpacing(4)
        usb_layout.addLayout(self.breadcrumb_layout)

        self.file_tree = QTreeWidget()
        self.file_tree.setHeaderLabels(["Tên", "Loại", "Kích thước"])
        self.file_tree.setRootIsDecorated(False)
        self.file_tree.setAlternatingRowColors(False)
        self.file_tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.file_tree.header().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.file_tree.header().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.file_tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        usb_layout.addWidget(self.file_tree)

        action_row = QHBoxLayout()
        btn_pull = QPushButton("Tải file về PC")
        btn_push = QPushButton("Chép từ PC vào thư mục này")
        btn_pull.clicked.connect(self._pull_remote)
        btn_push.clicked.connect(self._push_remote)
        action_row.addWidget(btn_pull)
        action_row.addWidget(btn_push)
        action_row.addStretch(1)
        usb_layout.addLayout(action_row)
        layout.addWidget(usb_box)

    def set_device_udid(self, udid: Optional[str]) -> None:
        self._udid = udid

    def _sftp(self) -> UsbSftpTransfer:
        return UsbSftpTransfer(
            udid=self._udid,
            username=self.ssh_user.text().strip() or "mobile",
            password=self.ssh_pass.text(),
        )

    def _toggle_local_drop(self, enabled: bool) -> None:
        if enabled:
            url = self.local_drop.start()
            self.lbl_drop_url.setText(f"Đang mở — Mở Safari trên iPhone vào: {url}")
            self.log_message.emit(f"LocalDrop đang chạy tại {url}")
        else:
            self.local_drop.stop()
            self.lbl_drop_url.setText("Trạng thái: Đã tắt")

    def _add_file_to_share(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Chọn file chia sẻ qua LocalDrop")
        if path:
            src = Path(path)
            dest = self.local_drop.shared_dir / src.name
            dest.write_bytes(src.read_bytes())
            self.log_message.emit(f"Đã đưa {src.name} vào LocalDrop Shared.")

    def _find_on_my_iphone(self) -> None:
        try:
            found = self._sftp().find_on_my_iphone_dir()
            if found:
                self.usb_mode_combo.setCurrentIndex(0)
                self._navigate_to(found)
                self.log_message.emit(f"Đã tìm thấy 'Tệp > Trên iPhone': {found}")
            else:
                self.log_message.emit("Không tìm thấy File Provider Storage (kiểm tra user/pass SSH).")
        except Exception as exc:
            self.log_message.emit(f"Lỗi SFTP tìm thư mục Tệp: {exc}")

    def _navigate_to(self, path: str, record_history: bool = True) -> None:
        clean = "/" + path.strip().strip("/") if path.strip() not in ("", "/") else "/"
        if record_history:
            if self._history_idx == -1 or self._history[self._history_idx] != clean:
                self._history = self._history[: self._history_idx + 1]
                self._history.append(clean)
                self._history_idx = len(self._history) - 1
        self.remote_path.setText(clean)
        self._update_nav_buttons()
        self._rebuild_breadcrumbs(clean)
        self._list_remote(clean)

    def _update_nav_buttons(self) -> None:
        self.btn_back.setEnabled(self._history_idx > 0)
        self.btn_fwd.setEnabled(0 <= self._history_idx < len(self._history) - 1)

    def _go_back(self) -> None:
        if self._history_idx > 0:
            self._history_idx -= 1
            self._navigate_to(self._history[self._history_idx], record_history=False)

    def _go_forward(self) -> None:
        if self._history_idx < len(self._history) - 1:
            self._history_idx += 1
            self._navigate_to(self._history[self._history_idx], record_history=False)

    def _go_up_dir(self) -> None:
        cur = self.remote_path.text().strip().rstrip("/")
        parent = "/" if not cur or cur == "/" else (cur.rsplit("/", 1)[0] or "/")
        self._navigate_to(parent)

    def _rebuild_breadcrumbs(self, path: str) -> None:
        while self.breadcrumb_layout.count():
            item = self.breadcrumb_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        parts = [p for p in path.split("/") if p]
        crumbs = [("/", "/")]
        acc = ""
        for p in parts:
            acc += f"/{p}"
            crumbs.append((p, acc))

        for idx, (label, target) in enumerate(crumbs):
            btn = QPushButton(label)
            btn.setStyleSheet(
                "QPushButton { background:#1e293b; padding:3px 8px; border-radius:4px; font-size:12px; }"
                "QPushButton:hover { background:#334155; }"
            )
            btn.clicked.connect(lambda _chk=False, t=target: self._navigate_to(t))
            self.breadcrumb_layout.addWidget(btn)
            if idx < len(crumbs) - 1:
                sep = QLabel(">")
                sep.setStyleSheet("color:#64748b;")
                self.breadcrumb_layout.addWidget(sep)
        self.breadcrumb_layout.addStretch(1)

    def _on_item_double_clicked(self, item: QTreeWidgetItem, _col: int) -> None:
        is_dir = bool(item.data(0, Qt.UserRole))
        if not is_dir:
            return
        folder = item.text(0)
        base = self.remote_path.text().strip().rstrip("/")
        next_path = f"{base}/{folder}" if base else f"/{folder}"
        self._navigate_to(next_path)

    def _list_remote(self, cur_path: str) -> None:
        dir_icon = self.style().standardIcon(QStyle.SP_DirIcon)
        file_icon = self.style().standardIcon(QStyle.SP_FileIcon)
        try:
            self.file_tree.clear()
            if self.usb_mode_combo.currentIndex() == 0:
                for entry in self._sftp().list_dir(cur_path):
                    kind = "Thư mục" if entry.is_dir else "Tệp"
                    size_str = "" if entry.is_dir else _format_size(entry.size)
                    node = QTreeWidgetItem([entry.name, kind, size_str])
                    node.setIcon(0, dir_icon if entry.is_dir else file_icon)
                    node.setData(0, Qt.UserRole, entry.is_dir)
                    self.file_tree.addTopLevelItem(node)
            else:
                for name in UsbAfcFileTransfer(self._udid).list_dir(cur_path):
                    node = QTreeWidgetItem([name, "AFC", ""])
                    node.setIcon(0, file_icon)
                    node.setData(0, Qt.UserRole, False)
                    self.file_tree.addTopLevelItem(node)
        except Exception as exc:
            self.log_message.emit(f"Lỗi mở thư mục {cur_path}: {exc}")

    def _pull_remote(self) -> None:
        cur = self.file_tree.currentItem()
        if not cur or bool(cur.data(0, Qt.UserRole)):
            return
        name = cur.text(0)
        remote = f"{self.remote_path.text().rstrip('/')}/{name}"
        dest, _ = QFileDialog.getSaveFileName(self, "Lưu file từ iPhone", name)
        if not dest:
            return
        try:
            if self.usb_mode_combo.currentIndex() == 0:
                self._sftp().pull_file(remote, dest)
            else:
                UsbAfcFileTransfer(self._udid).pull_file(remote, dest)
            self.log_message.emit(f"Đã tải {remote} -> {dest}")
        except Exception as exc:
            self.log_message.emit(f"Lỗi tải file: {exc}")

    def _push_remote(self) -> None:
        src, _ = QFileDialog.getOpenFileName(self, "Chọn file đẩy vào iPhone")
        if not src:
            return
        src_path = Path(src)
        cur_dir = self.remote_path.text().strip().rstrip("/")
        remote = f"{cur_dir}/{src_path.name}" if cur_dir else f"/{src_path.name}"
        try:
            if self.usb_mode_combo.currentIndex() == 0:
                self._sftp().push_file(src_path, remote)
            else:
                UsbAfcFileTransfer(self._udid).push_file(src_path, remote)
            self.log_message.emit(f"Đã đẩy {src_path.name} -> {remote}")
            self._list_remote(cur_dir or "/")
        except Exception as exc:
            self.log_message.emit(f"Lỗi đẩy file: {exc}")
