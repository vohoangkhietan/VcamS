"""Image (PNG/JPG/BMP) and Video (MP4/MOV) source engine."""

from enum import Enum
import logging
from pathlib import Path
import time
from typing import Optional

import cv2
import numpy as np

logger = logging.getLogger(__name__)

SUPPORTED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp"}
SUPPORTED_VIDEO_EXTS = {".mp4", ".mov"}


class PlaybackState(str, Enum):
    """Playback state for MediaSource."""

    STOPPED = "stopped"
    PLAYING = "playing"
    PAUSED = "paused"


class MediaSourceEngine:
    """Unified media reader supporting static images and looping/speed-controlled videos."""

    def __init__(self) -> None:
        self._path: Optional[Path] = None
        self._is_image = False
        self._image_rgb: Optional[np.ndarray] = None
        self._cap: Optional[cv2.VideoCapture] = None
        self._native_fps: float = 30.0
        self._state = PlaybackState.STOPPED
        self.loop = True
        self.speed = 1.0
        self._last_frame_ts = 0.0
        self._current_rgb: Optional[np.ndarray] = None

    @property
    def state(self) -> PlaybackState:
        return self._state

    @property
    def source_path(self) -> Optional[Path]:
        return self._path

    def load(self, file_path: str | Path) -> bool:
        """Load an image or video file and prepare playback."""
        self.stop()
        path = Path(file_path)
        if not path.is_file():
            logger.error("Không tìm thấy file media: %s", path)
            return False

        ext = path.suffix.lower()
        if ext in SUPPORTED_IMAGE_EXTS:
            bgr = cv2.imread(str(path), cv2.IMREAD_COLOR)
            if bgr is None:
                logger.error("Không đọc được ảnh: %s", path)
                return False
            self._image_rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            self._current_rgb = self._image_rgb
            self._is_image = True
            self._path = path
            self._state = PlaybackState.PLAYING
            return True

        if ext in SUPPORTED_VIDEO_EXTS:
            cap = cv2.VideoCapture(str(path))
            if not cap.isOpened():
                logger.error("Không mở được video: %s", path)
                return False
            fps = cap.get(cv2.CAP_PROP_FPS)
            self._native_fps = fps if fps and fps > 1.0 else 30.0
            self._cap = cap
            self._is_image = False
            self._image_rgb = None
            self._path = path
            self._state = PlaybackState.PLAYING
            self._last_frame_ts = 0.0
            return True

        logger.error("Định dạng media chưa hỗ trợ: %s", ext)
        return False

    def play(self) -> None:
        if self._path is not None:
            self._state = PlaybackState.PLAYING

    def pause(self) -> None:
        if self._state == PlaybackState.PLAYING:
            self._state = PlaybackState.PAUSED

    def resume(self) -> None:
        if self._state == PlaybackState.PAUSED:
            self._state = PlaybackState.PLAYING

    def stop(self) -> None:
        self._state = PlaybackState.STOPPED
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._image_rgb = None
        self._current_rgb = None
        self._path = None

    def set_speed(self, speed: float) -> None:
        """Clamp playback speed between 0.25x and 4.0x."""
        self.speed = max(0.25, min(4.0, float(speed)))

    def next_frame(self, now: Optional[float] = None) -> Optional[np.ndarray]:
        """Return the current RGB frame respecting pause, loop, and playback speed."""
        if self._state == PlaybackState.STOPPED:
            return None
        if self._is_image:
            return self._image_rgb
        if self._cap is None:
            return None
        if self._state == PlaybackState.PAUSED:
            return self._current_rgb

        ts = time.monotonic() if now is None else now
        frame_interval = 1.0 / (self._native_fps * self.speed)
        if self._current_rgb is not None and (ts - self._last_frame_ts) < frame_interval:
            return self._current_rgb

        ok, bgr = self._cap.read()
        if not ok:
            if self.loop:
                self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                ok, bgr = self._cap.read()
            if not ok:
                self._state = PlaybackState.PAUSED
                return self._current_rgb

        self._last_frame_ts = ts
        self._current_rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        return self._current_rgb
