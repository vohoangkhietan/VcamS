"""Unit tests for Protocol binary framing and MirrorReceiver."""

import sys
import unittest
from pathlib import Path

import cv2
import numpy as np

WINDOWS_DIR = Path(__file__).resolve().parents[2] / "Windows"
if str(WINDOWS_DIR) not in sys.path:
    sys.path.insert(0, str(WINDOWS_DIR))

from Protocol import HEADER_SIZE, MessageType, decode_header, encode_packet  # noqa: E402
from ScreenMirroring import MirrorReceiver, decode_frame_payload  # noqa: E402


class TestProtocol(unittest.TestCase):
    """Verify 32-byte binary framing encode/decode."""

    def test_encode_and_decode_roundtrip(self) -> None:
        payload = b"hello-iphone-frame"
        raw = encode_packet(
            MessageType.FRAME,
            payload=payload,
            message_id=42,
            session_id=7,
            timestamp=1700000000.5,
        )
        self.assertEqual(len(raw), HEADER_SIZE + len(payload))
        ver, msg_type, plen, mid, sid, ts = decode_header(raw[:HEADER_SIZE])
        self.assertEqual(ver, 1)
        self.assertEqual(msg_type, MessageType.FRAME)
        self.assertEqual(plen, len(payload))
        self.assertEqual(mid, 42)
        self.assertEqual(sid, 7)
        self.assertAlmostEqual(ts, 1700000000.5, places=4)
        self.assertEqual(raw[HEADER_SIZE:], payload)

    def test_invalid_magic_raises(self) -> None:
        bad = b"XX" + b"\x00" * (HEADER_SIZE - 2)
        with self.assertRaises(ValueError):
            decode_header(bad)


class TestMirrorReceiver(unittest.TestCase):
    """Verify frame decoding and bounded queue backpressure."""

    def test_decode_jpeg_frame_payload(self) -> None:
        img = np.zeros((64, 48, 3), dtype=np.uint8)
        img[:, :] = (10, 120, 240)  # BGR
        ok, enc = cv2.imencode(".jpg", img)
        self.assertTrue(ok)
        rgb = decode_frame_payload(enc.tobytes())
        self.assertIsNotNone(rgb)
        self.assertEqual(rgb.shape, (64, 48, 3))

    def test_bounded_queue_drops_oldest_frames(self) -> None:
        receiver = MirrorReceiver(on_frame=lambda _r, _s: None, max_queue_size=2)
        for idx in range(5):
            receiver._enqueue_frame(f"frame-{idx}".encode("ascii"), float(idx))

        self.assertEqual(receiver._frame_queue.qsize(), 2)
        self.assertEqual(receiver._stats.frame_drops, 3)
        first = receiver._frame_queue.get_nowait()[0]
        second = receiver._frame_queue.get_nowait()[0]
        self.assertEqual(first, b"frame-3")
        self.assertEqual(second, b"frame-4")


if __name__ == "__main__":
    unittest.main()
