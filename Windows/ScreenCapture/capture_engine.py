"""Windows screen, window, and region capture engine."""

from dataclasses import dataclass
import logging
from typing import List, Optional, Tuple

import numpy as np
from PIL import ImageGrab

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CaptureRegion:
    """Screen capture bounding box in desktop coordinates."""

    x: int
    y: int
    width: int
    height: int

    def as_bbox(self) -> Tuple[int, int, int, int]:
        """Return (left, top, right, bottom) tuple for ImageGrab."""
        return (self.x, self.y, self.x + max(1, self.width), self.y + max(1, self.height))


@dataclass(frozen=True)
class WindowInfo:
    """Metadata for a visible top-level Windows application window."""

    hwnd: int
    title: str
    rect: CaptureRegion


class ScreenCaptureEngine:
    """Captures full screen, specific monitors, windows, or custom regions as RGB arrays."""

    @staticmethod
    def list_monitors() -> List[CaptureRegion]:
        """Enumerate connected Windows monitors with their virtual desktop coordinates."""
        try:
            import win32api
        except ImportError:
            return []

        monitors: List[CaptureRegion] = []
        for _hmon, _hdc, rect in win32api.EnumDisplayMonitors():
            left, top, right, bottom = rect
            monitors.append(
                CaptureRegion(x=left, y=top, width=right - left, height=bottom - top)
            )
        return monitors

    @staticmethod
    def list_windows() -> List[WindowInfo]:
        """List visible non-empty top-level windows on Windows."""
        try:
            import win32gui
        except ImportError:
            return []

        results: List[WindowInfo] = []

        def _enum_cb(hwnd: int, _extra: object) -> None:
            if not win32gui.IsWindowVisible(hwnd):
                return
            title = win32gui.GetWindowText(hwnd)
            if not title or title.strip() == "":
                return
            left, top, right, bottom = win32gui.GetWindowRect(hwnd)
            w, h = right - left, bottom - top
            if w <= 10 or h <= 10:
                return
            results.append(
                WindowInfo(
                    hwnd=hwnd,
                    title=title,
                    rect=CaptureRegion(x=left, y=top, width=w, height=h),
                )
            )

        win32gui.EnumWindows(_enum_cb, None)
        return results

    @staticmethod
    def capture_full_screen(monitor_index: Optional[int] = None) -> Optional[np.ndarray]:
        """Capture either all screens or a specific monitor index as an RGB numpy array."""
        try:
            if monitor_index is not None:
                monitors = ScreenCaptureEngine.list_monitors()
                if 0 <= monitor_index < len(monitors):
                    return ScreenCaptureEngine.capture_region(monitors[monitor_index])
            img = ImageGrab.grab(all_screens=True)
            return np.asarray(img.convert("RGB"))
        except Exception as exc:
            logger.error("Lỗi chụp toàn màn hình: %s", exc)
            return None

    @staticmethod
    def capture_region(region: CaptureRegion) -> Optional[np.ndarray]:
        """Capture a specific desktop bounding box as an RGB numpy array."""
        try:
            img = ImageGrab.grab(bbox=region.as_bbox(), all_screens=True)
            return np.asarray(img.convert("RGB"))
        except Exception as exc:
            logger.error("Lỗi chụp vùng màn hình %s: %s", region, exc)
            return None

    @staticmethod
    def capture_window(hwnd: int) -> Optional[np.ndarray]:
        """Capture the current bounding box of a window handle."""
        try:
            import win32gui

            if not win32gui.IsWindow(hwnd) or win32gui.IsIconic(hwnd):
                return None
            left, top, right, bottom = win32gui.GetWindowRect(hwnd)
            if right - left <= 1 or bottom - top <= 1:
                return None
            return ScreenCaptureEngine.capture_region(
                CaptureRegion(x=left, y=top, width=right - left, height=bottom - top)
            )
        except Exception as exc:
            logger.error("Lỗi chụp cửa sổ hwnd=%s: %s", hwnd, exc)
            return None
