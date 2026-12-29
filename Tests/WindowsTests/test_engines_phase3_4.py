"""Unit tests for RemoteControl, MediaSource, FrameProcessor, and LocalDrop."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.request import Request, urlopen

import cv2
import numpy as np

WINDOWS_DIR = Path(__file__).resolve().parents[2] / "Windows"
if str(WINDOWS_DIR) not in sys.path:
    sys.path.insert(0, str(WINDOWS_DIR))

from FileTransfer import LocalDropServer  # noqa: E402
from FrameProcessing import FrameProcessor, ProcessingConfig  # noqa: E402
from MediaSource import MediaSourceEngine, PlaybackState  # noqa: E402
from Protocol import HEADER_SIZE, MessageType, decode_header  # noqa: E402
from RemoteControl import (  # noqa: E402
    ControlMode,
    NormalizedPoint,
    RemoteControlEngine,
    map_widget_to_normalized,
)


class TestRemoteControlEngine(unittest.TestCase):
    """Verify coordinate mapping, View Only lock, and gesture packet generation."""

    def test_keep_aspect_ratio_coordinate_mapping(self) -> None:
        # Widget 400x400 displaying 200x400 video -> scale=1.0, drawn 200x400 centered at x=[100..300]
        self.assertIsNone(map_widget_to_normalized(50, 200, 400, 400, 200, 400))
        pt = map_widget_to_normalized(200, 200, 400, 400, 200, 400)
        self.assertIsNotNone(pt)
        self.assertAlmostEqual(pt.x, 0.5, places=3)
        self.assertAlmostEqual(pt.y, 0.5, places=3)

    def test_view_only_blocks_input_and_remote_mode_emits_tap_and_swipe(self) -> None:
        sent: list[bytes] = []
        rc = RemoteControlEngine(send_packet=sent.append, mode=ControlMode.VIEW_ONLY)
        rc.on_mouse_press(NormalizedPoint(0.5, 0.5), now=1.0)
        self.assertIsNone(rc.on_mouse_release(NormalizedPoint(0.5, 0.5), now=1.1))
        self.assertEqual(len(sent), 0)

        rc.mode = ControlMode.REMOTE_CONTROL
        rc.on_mouse_press(NormalizedPoint(0.2, 0.3), now=2.0)
        pkt = rc.on_mouse_release(NormalizedPoint(0.2, 0.3), now=2.1)
        self.assertIsNotNone(pkt)
        _, msg_type, _, _, _, _ = decode_header(pkt[:HEADER_SIZE])
        self.assertEqual(msg_type, MessageType.TOUCH)
        body = json.loads(pkt[HEADER_SIZE:].decode("utf-8"))
        self.assertEqual(body["action"], "tap")

        rc.on_mouse_press(NormalizedPoint(0.1, 0.1), now=3.0)
        swipe_pkt = rc.on_mouse_release(NormalizedPoint(0.8, 0.1), now=3.1)
        _, msg_type2, _, _, _, _ = decode_header(swipe_pkt[:HEADER_SIZE])
        self.assertEqual(msg_type2, MessageType.SWIPE)

        rc.emergency_stop()
        self.assertFalse(rc.is_input_allowed)
        self.assertIsNone(rc.send_navigation("HOME"))


class TestMediaAndFrameProcessing(unittest.TestCase):
    """Verify static image loading, transformations, and bounded queue drops."""

    def test_image_source_and_frame_processor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            img_path = Path(tmp) / "sample.png"
            bgr = np.zeros((100, 200, 3), dtype=np.uint8)
            bgr[:, :] = (0, 255, 0)
            cv2.imwrite(str(img_path), bgr)

            media = MediaSourceEngine()
            self.assertTrue(media.load(img_path))
            self.assertEqual(media.state, PlaybackState.PLAYING)
            rgb = media.next_frame()
            self.assertIsNotNone(rgb)
            self.assertEqual(rgb.shape, (100, 200, 3))

            proc = FrameProcessor(
                config=ProcessingConfig(target_width=320, target_height=240, target_fps=15),
                max_queue_size=2,
            )
            for idx in range(4):
                proc.process_and_enqueue(rgb, now=float(idx + 1))

            self.assertEqual(proc.queue.qsize(), 2)
            self.assertEqual(proc.frame_drops, 2)
            media.stop()


class TestLocalDropServer(unittest.TestCase):
    """Verify AirDrop-like LAN HTTP upload and download over localhost."""

    def test_upload_and_download_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            shared = Path(tmp) / "shared"
            received = Path(tmp) / "received"
            shared.mkdir()
            (shared / "hello.txt").write_bytes(b"pc-to-iphone")

            srv = LocalDropServer(shared_dir=shared, received_dir=received, port=0)
            srv.start()
            try:
                port = srv._server.server_port
                with urlopen(f"http://127.0.0.1:{port}/download/hello.txt") as resp:
                    self.assertEqual(resp.read(), b"pc-to-iphone")

                boundary = "----VcamBoundary"
                body = (
                    f"--{boundary}\r\n"
                    'Content-Disposition: form-data; name="file"; filename="photo.jpg"\r\n'
                    "Content-Type: image/jpeg\r\n\r\n"
                ).encode("utf-8") + b"FAKEJPEG" + f"\r\n--{boundary}--\r\n".encode("utf-8")
                req = Request(
                    f"http://127.0.0.1:{port}/upload",
                    data=body,
                    headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
                    method="POST",
                )
                with urlopen(req) as resp:
                    self.assertEqual(resp.status, 200)
                self.assertEqual((received / "photo.jpg").read_bytes(), b"FAKEJPEG")
            finally:
                srv.stop()


if __name__ == "__main__":
    unittest.main()
