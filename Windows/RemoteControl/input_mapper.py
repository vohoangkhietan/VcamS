"""Mouse, keyboard, and navigation command mapper for iPhone Remote Control."""

from dataclasses import dataclass
from enum import Enum
import json
import time
from typing import Callable, Optional, Tuple

from Protocol import MessageType, encode_packet


class ControlMode(str, Enum):
    """Operating modes for Remote Control safety and isolation."""

    VIEW_ONLY = "view_only"
    REMOTE_CONTROL = "remote_control"
    STREAMING_ONLY = "streaming_only"
    FULL_TEST = "full_test"


@dataclass(frozen=True)
class NormalizedPoint:
    """Device-independent screen coordinate in range [0.0, 1.0]."""

    x: float
    y: float


def map_widget_to_normalized(
    widget_x: float,
    widget_y: float,
    widget_w: float,
    widget_h: float,
    video_w: int,
    video_h: int,
) -> Optional[NormalizedPoint]:
    """Map a mouse position inside a KeepAspectRatio widget to [0.0, 1.0] device coordinates."""
    if widget_w <= 0 or widget_h <= 0 or video_w <= 0 or video_h <= 0:
        return None

    scale = min(widget_w / video_w, widget_h / video_h)
    drawn_w = video_w * scale
    drawn_h = video_h * scale
    offset_x = (widget_w - drawn_w) / 2.0
    offset_y = (widget_h - drawn_h) / 2.0

    rel_x = (widget_x - offset_x) / drawn_w
    rel_y = (widget_y - offset_y) / drawn_h

    if rel_x < 0.0 or rel_x > 1.0 or rel_y < 0.0 or rel_y > 1.0:
        return None
    return NormalizedPoint(x=round(rel_x, 4), y=round(rel_y, 4))


class RemoteControlEngine:
    """Translates Windows mouse/keyboard events into framed protocol packets."""

    LONG_PRESS_THRESHOLD_SEC = 0.45
    DRAG_DISTANCE_THRESHOLD = 0.015

    def __init__(
        self,
        send_packet: Optional[Callable[[bytes], None]] = None,
        mode: ControlMode = ControlMode.VIEW_ONLY,
    ) -> None:
        self._send_packet = send_packet
        self.mode = mode
        self._emergency_stopped = False
        self._msg_counter = 0
        self._press_start: Optional[Tuple[NormalizedPoint, float]] = None

    @property
    def is_input_allowed(self) -> bool:
        """Return True only when mode permits control and emergency stop is inactive."""
        return (
            not self._emergency_stopped
            and self.mode in (ControlMode.REMOTE_CONTROL, ControlMode.FULL_TEST)
        )

    def emergency_stop(self) -> None:
        """Immediately lock out all remote input and switch to VIEW_ONLY."""
        self._emergency_stopped = True
        self.mode = ControlMode.VIEW_ONLY
        self._press_start = None

    def reset_emergency_stop(self, mode: ControlMode = ControlMode.REMOTE_CONTROL) -> None:
        """Re-enable input after an emergency stop."""
        self._emergency_stopped = False
        self.mode = mode

    def on_mouse_press(self, point: NormalizedPoint, now: Optional[float] = None) -> None:
        """Record press location and timestamp for Tap/LongPress/Drag disambiguation."""
        if not self.is_input_allowed:
            return
        self._press_start = (point, time.monotonic() if now is None else now)

    def on_mouse_release(
        self, point: NormalizedPoint, now: Optional[float] = None
    ) -> Optional[bytes]:
        """Emit TAP, LONG_PRESS (TOUCH), or SWIPE/DRAG packet on mouse release."""
        if not self.is_input_allowed or self._press_start is None:
            self._press_start = None
            return None

        start_pt, start_ts = self._press_start
        self._press_start = None
        end_ts = time.monotonic() if now is None else now
        duration = max(0.0, end_ts - start_ts)

        dx = point.x - start_pt.x
        dy = point.y - start_pt.y
        dist = (dx * dx + dy * dy) ** 0.5

        if dist >= self.DRAG_DISTANCE_THRESHOLD:
            msg_type = MessageType.DRAG if duration >= self.LONG_PRESS_THRESHOLD_SEC else MessageType.SWIPE
            return self._emit_json(
                msg_type,
                {
                    "start_x": start_pt.x,
                    "start_y": start_pt.y,
                    "end_x": point.x,
                    "end_y": point.y,
                    "duration_ms": int(duration * 1000),
                },
            )

        action = "long_press" if duration >= self.LONG_PRESS_THRESHOLD_SEC else "tap"
        return self._emit_json(
            MessageType.TOUCH,
            {
                "action": action,
                "x": point.x,
                "y": point.y,
                "duration_ms": int(duration * 1000),
            },
        )

    def send_double_tap(self, point: NormalizedPoint) -> Optional[bytes]:
        """Emit a double-tap event at the normalized coordinates."""
        if not self.is_input_allowed:
            return None
        return self._emit_json(
            MessageType.TOUCH,
            {"action": "double_tap", "x": point.x, "y": point.y, "duration_ms": 80},
        )

    def send_text(self, text: str) -> Optional[bytes]:
        """Emit a keyboard text input command."""
        if not self.is_input_allowed or not text:
            return None
        return self._emit_json(MessageType.KEYBOARD, {"action": "text", "text": text})

    def send_navigation(self, command: str) -> Optional[bytes]:
        """Emit a navigation command (HOME, APP_SWITCHER, BACK, SCREENSHOT)."""
        if not self.is_input_allowed:
            return None
        return self._emit_json(MessageType.NAVIGATION, {"command": command.upper()})

    def _emit_json(self, msg_type: MessageType, body: dict) -> bytes:
        self._msg_counter += 1
        pkt = encode_packet(
            msg_type=msg_type,
            payload=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            message_id=self._msg_counter,
        )
        if self._send_packet is not None:
            self._send_packet(pkt)
        return pkt
