"""Movable, resizable, lockable transparent screen region selection overlay."""

from PyQt5.QtCore import QPoint, QRect, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPen
from PyQt5.QtWidgets import QWidget

from .capture_engine import CaptureRegion


class RegionSelectionOverlay(QWidget):
    """Floating transparent frame showing X/Y/Width/Height for region capture."""

    region_changed = pyqtSignal(object)

    HANDLE_SIZE = 14
    MIN_WIDTH = 80
    MIN_HEIGHT = 80

    def __init__(self, initial: CaptureRegion | None = None) -> None:
        super().__init__()
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setMouseTracking(True)

        rect = initial or CaptureRegion(x=200, y=150, width=640, height=480)
        self.setGeometry(rect.x, rect.y, rect.width, rect.height)

        self.locked = False
        self._dragging = False
        self._resizing = False
        self._drag_offset = QPoint()

    def get_region(self) -> CaptureRegion:
        """Return the current desktop bounding box."""
        g = self.geometry()
        return CaptureRegion(x=g.x(), y=g.y(), width=g.width(), height=g.height())

    def set_locked(self, locked: bool) -> None:
        """Lock or unlock moving/resizing of the selection frame."""
        self.locked = locked
        self.update()

    def paintEvent(self, _event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        border_color = QColor("#f59e0b") if self.locked else QColor("#38bdf8")
        pen = QPen(border_color, 3)
        painter.setPen(pen)
        painter.drawRect(QRect(1, 1, self.width() - 3, self.height() - 3))

        # Bottom-right resize handle
        if not self.locked:
            painter.fillRect(
                self.width() - self.HANDLE_SIZE,
                self.height() - self.HANDLE_SIZE,
                self.HANDLE_SIZE,
                self.HANDLE_SIZE,
                border_color,
            )

        # HUD badge displaying X/Y/W/H and lock state
        g = self.geometry()
        lock_tag = "LOCKED" if self.locked else "UNLOCKED"
        badge = f"X:{g.x()} Y:{g.y()} | {g.width()}x{g.height()} [{lock_tag}]"
        painter.fillRect(6, 6, 280, 24, QColor(15, 23, 42, 210))
        painter.setPen(QColor("#f8fafc"))
        painter.drawText(12, 22, badge)

    def _in_resize_handle(self, pos: QPoint) -> bool:
        return (
            pos.x() >= self.width() - self.HANDLE_SIZE - 4
            and pos.y() >= self.height() - self.HANDLE_SIZE - 4
        )

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if self.locked or event.button() != Qt.LeftButton:
            return
        if self._in_resize_handle(event.pos()):
            self._resizing = True
        else:
            self._dragging = True
            self._drag_offset = event.globalPos() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self.locked:
            self.setCursor(Qt.ArrowCursor)
            return
        if self._resizing:
            new_w = max(self.MIN_WIDTH, event.pos().x())
            new_h = max(self.MIN_HEIGHT, event.pos().y())
            self.resize(new_w, new_h)
            self.region_changed.emit(self.get_region())
        elif self._dragging:
            self.move(event.globalPos() - self._drag_offset)
            self.region_changed.emit(self.get_region())
        elif self._in_resize_handle(event.pos()):
            self.setCursor(Qt.SizeFDiagCursor)
        else:
            self.setCursor(Qt.SizeAllCursor)

    def mouseReleaseEvent(self, _event) -> None:  # noqa: N802
        self._dragging = False
        self._resizing = False
        self.region_changed.emit(self.get_region())
