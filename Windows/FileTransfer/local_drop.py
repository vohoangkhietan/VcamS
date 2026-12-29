"""LocalDrop: AirDrop-style Wi-Fi LAN file sharing between Windows and iPhone Safari."""

import html
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import logging
import mimetypes
from pathlib import Path
import re
import socket
import threading
from typing import Optional
from urllib.parse import quote, unquote

logger = logging.getLogger(__name__)


def get_lan_ip() -> str:
    """Detect the primary LAN IPv4 address of this Windows machine."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def _sanitize_filename(name: str) -> str:
    base = Path(name).name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned or "upload.bin"


def _parse_multipart_file(content_type: str, body: bytes) -> Optional[tuple[str, bytes]]:
    """Extract (filename, content) from a multipart/form-data HTTP request body."""
    match = re.search(r"boundary=([^\s;]+)", content_type)
    if not match:
        return None
    boundary = match.group(1).strip('"').encode("ascii", errors="ignore")
    parts = body.split(b"--" + boundary)
    for part in parts:
        if b"Content-Disposition:" not in part or b"\r\n\r\n" not in part:
            continue
        header_raw, payload = part.split(b"\r\n\r\n", 1)
        header_text = header_raw.decode("utf-8", errors="replace")
        fn_match = re.search(r'filename="([^"]+)"', header_text)
        if not fn_match:
            continue
        if payload.endswith(b"\r\n"):
            payload = payload[:-2]
        return _sanitize_filename(fn_match.group(1)), payload
    return None


class LocalDropServer:
    """Lightweight LAN HTTP server enabling instant AirDrop-like transfers via iPhone Safari."""

    def __init__(
        self,
        shared_dir: str | Path,
        received_dir: str | Path,
        port: int = 9600,
    ) -> None:
        self.shared_dir = Path(shared_dir)
        self.received_dir = Path(received_dir)
        self.shared_dir.mkdir(parents=True, exist_ok=True)
        self.received_dir.mkdir(parents=True, exist_ok=True)
        self.port = port
        self._server: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    @property
    def url(self) -> str:
        actual_port = self._server.server_port if self._server else self.port
        return f"http://{get_lan_ip()}:{actual_port}"

    def start(self) -> str:
        """Start the LocalDrop HTTP server in a daemon thread and return its LAN URL."""
        self.stop()
        shared_dir = self.shared_dir
        received_dir = self.received_dir

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args) -> None:  # noqa: A002
                logger.debug("LocalDrop: " + format, *args)

            def do_GET(self) -> None:  # noqa: N802
                if self.path.startswith("/download/"):
                    rel = unquote(self.path[len("/download/") :])
                    safe_name = Path(rel).name
                    target = shared_dir / safe_name
                    if not target.is_file():
                        self.send_error(HTTPStatus.NOT_FOUND, "File not found")
                        return
                    ctype, _ = mimetypes.guess_type(str(target))
                    data = target.read_bytes()
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", ctype or "application/octet-stream")
                    self.send_header(
                        "Content-Disposition",
                        f'attachment; filename="{safe_name}"',
                    )
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return

                files = sorted(p.name for p in shared_dir.iterdir() if p.is_file())
                items_html = "".join(
                    f'<li><a href="/download/{quote(f)}">{html.escape(f)}</a></li>'
                    for f in files
                ) or "<li>Chưa có file nào được chia sẻ từ PC.</li>"

                page = f"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>VCam LocalDrop</title>
<style>
body{{font-family:-apple-system,sans-serif;background:#111827;color:#f3f4f6;padding:20px;max-width:520px;margin:auto}}
h2{{color:#38bdf8}} .card{{background:#1f2937;padding:16px;border-radius:12px;margin-bottom:16px}}
a{{color:#60a5fa;text-decoration:none}} li{{margin:8px 0}}
button{{background:#2563eb;color:#fff;border:none;padding:10px 16px;border-radius:8px;font-size:16px;width:100%}}
input[type=file]{{margin:10px 0;width:100%}}
</style></head><body>
<h2>VCam LocalDrop (PC ↔ iPhone)</h2>
<div class="card"><h3>Gửi từ iPhone sang PC</h3>
<form method="post" action="/upload" enctype="multipart/form-data">
<input type="file" name="file" required>
<button type="submit">Gửi lên Windows</button>
</form></div>
<div class="card"><h3>Tải từ PC về iPhone</h3><ul>{items_html}</ul></div>
</body></html>""".encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(page)))
                self.end_headers()
                self.wfile.write(page)

            def do_POST(self) -> None:  # noqa: N802
                if self.path != "/upload":
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 200 * 1024 * 1024:
                    self.send_error(HTTPStatus.BAD_REQUEST, "Invalid upload size")
                    return
                body = self.rfile.read(length)
                parsed = _parse_multipart_file(self.headers.get("Content-Type", ""), body)
                if parsed is None:
                    self.send_error(HTTPStatus.BAD_REQUEST, "Invalid multipart payload")
                    return
                filename, content = parsed
                dest = received_dir / filename
                dest.write_bytes(content)
                self.send_response(HTTPStatus.SEE_OTHER)
                self.send_header("Location", "/")
                self.end_headers()

        self._server = ThreadingHTTPServer(("0.0.0.0", self.port), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self.url

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        self._thread = None
