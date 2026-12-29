"""Frame processing pipeline: resize, rotate, flip, JPEG encode, FPS pacing, bounded queue."""

from dataclasses import dataclass
import queue
import time
from typing import Optional, Tuple

import cv2
import numpy as np


@dataclass
class ProcessingConfig:
    """Target output geometry, orientation, compression, and FPS."""

    target_width: int = 640
    target_height: int = 480
    target_fps: int = 15
    jpeg_quality: int = 75
    rotation_deg: int = 0  # 0, 90, 180, 270
    flip_horizontal: bool = False
    flip_vertical: bool = False
    keep_aspect_ratio: bool = True


@dataclass
class ProcessedFrame:
    """Encoded frame ready for transport transmission."""

    jpeg_bytes: bytes
    width: int
    height: int
    timestamp: float


class FrameProcessor:
    """Transforms raw RGB frames into compressed packets with bounded-queue backpressure."""

    def __init__(self, config: Optional[ProcessingConfig] = None, max_queue_size: int = 2) -> None:
        self.config = config or ProcessingConfig()
        self.queue: queue.Queue[ProcessedFrame] = queue.Queue(maxsize=max_queue_size)
        self.frame_drops = 0
        self._last_emit_ts = 0.0

    def should_emit(self, now: Optional[float] = None) -> bool:
        """Return True if enough time has elapsed for the configured target_fps."""
        fps = max(1, min(60, self.config.target_fps))
        ts = time.monotonic() if now is None else now
        if (ts - self._last_emit_ts) >= (1.0 / fps):
            self._last_emit_ts = ts
            return True
        return False

    def transform_rgb(self, rgb: np.ndarray) -> np.ndarray:
        """Apply rotation, flip, and resize to an RGB frame."""
        frame = rgb
        rot = self.config.rotation_deg % 360
        if rot == 90:
            frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
        elif rot == 180:
            frame = cv2.rotate(frame, cv2.ROTATE_180)
        elif rot == 270:
            frame = cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)

        if self.config.flip_horizontal and self.config.flip_vertical:
            frame = cv2.flip(frame, -1)
        elif self.config.flip_horizontal:
            frame = cv2.flip(frame, 1)
        elif self.config.flip_vertical:
            frame = cv2.flip(frame, 0)

        tw = max(16, self.config.target_width)
        th = max(16, self.config.target_height)
        h, w = frame.shape[:2]
        if w == tw and h == th:
            return frame

        if self.config.keep_aspect_ratio:
            scale = min(tw / w, th / h)
            nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
            resized = cv2.resize(frame, (nw, nh), interpolation=cv2.INTER_AREA)
            canvas = np.zeros((th, tw, 3), dtype=np.uint8)
            ox = (tw - nw) // 2
            oy = (th - nh) // 2
            canvas[oy : oy + nh, ox : ox + nw] = resized
            return canvas

        return cv2.resize(frame, (tw, th), interpolation=cv2.INTER_AREA)

    def process_and_enqueue(self, rgb: np.ndarray, now: Optional[float] = None) -> Optional[ProcessedFrame]:
        """Transform, JPEG-encode, and push into the bounded queue (dropping oldest on overflow)."""
        if not self.should_emit(now=now):
            return None

        transformed = self.transform_rgb(rgb)
        bgr = cv2.cvtColor(transformed, cv2.COLOR_RGB2BGR)
        quality = max(10, min(95, self.config.jpeg_quality))
        ok, buf = cv2.imencode(".jpg", bgr, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
        if not ok:
            return None

        item = ProcessedFrame(
            jpeg_bytes=buf.tobytes(),
            width=transformed.shape[1],
            height=transformed.shape[0],
            timestamp=time.time(),
        )
        if self.queue.full():
            try:
                self.queue.get_nowait()
                self.frame_drops += 1
            except queue.Empty:
                pass
        try:
            self.queue.put_nowait(item)
        except queue.Full:
            self.frame_drops += 1
        return item
