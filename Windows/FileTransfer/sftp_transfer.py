"""SFTP file transfer over USB usbmuxd (port 22) for full access including 'On My iPhone'."""

from contextlib import contextmanager
from dataclasses import dataclass
import logging
from pathlib import Path, PurePosixPath
import stat
from typing import Iterator, List, Optional

import paramiko

from DeviceManager import UsbDeviceDetector
from USBTransport import UsbTransport

logger = logging.getLogger(__name__)

APP_GROUP_BASE = "/var/mobile/Containers/Shared/AppGroup"


@dataclass(frozen=True)
class SftpEntry:
    """Represents a file or folder inside the iPhone filesystem."""

    name: str
    is_dir: bool
    size: int


class UsbSftpTransfer:
    """Manages SFTP operations over Lightning USB usbmuxd without needing Wi-Fi."""

    def __init__(
        self,
        udid: Optional[str] = None,
        username: str = "mobile",
        password: str = "alpine",
        ssh_port: int = 22,
    ) -> None:
        self.udid = udid
        self.username = username
        self.password = password
        self.ssh_port = ssh_port

    def _resolve_udid(self) -> str:
        if self.udid:
            return self.udid
        devices = UsbDeviceDetector().list_usb_devices()
        if not devices:
            raise ConnectionError("Không tìm thấy iPhone qua USB.")
        self.udid = devices[0].udid
        return self.udid

    @contextmanager
    def _open_sftp(self) -> Iterator[paramiko.SFTPClient]:
        udid = self._resolve_udid()
        usb = UsbTransport(udid=udid, remote_port=self.ssh_port, connect_timeout=8.0)
        if not usb.connect() or usb._sock is None:
            raise ConnectionError(f"Không thể kết nối cổng SSH {self.ssh_port} qua USB usbmuxd.")

        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        sftp = None
        try:
            client.connect(
                hostname="127.0.0.1",
                port=self.ssh_port,
                username=self.username,
                password=self.password,
                sock=usb._sock,
                look_for_keys=False,
                allow_agent=False,
                timeout=8.0,
            )
            sftp = client.open_sftp()
            yield sftp
        finally:
            if sftp is not None:
                try:
                    sftp.close()
                except Exception:
                    pass
            try:
                client.close()
            except Exception:
                pass
            usb.disconnect()

    def find_on_my_iphone_dir(self) -> Optional[str]:
        """Locate the iOS Files app 'On My iPhone' (File Provider Storage) path."""
        with self._open_sftp() as sftp:
            try:
                groups = sftp.listdir(APP_GROUP_BASE)
            except IOError:
                return None

            for group_id in groups:
                candidate = f"{APP_GROUP_BASE}/{group_id}/File Provider Storage"
                try:
                    attr = sftp.stat(candidate)
                    if stat.S_ISDIR(attr.st_mode):
                        return candidate
                except IOError:
                    continue
        return None

    def list_dir(self, remote_dir: str) -> List[SftpEntry]:
        """List entries in a remote directory sorted with folders first."""
        with self._open_sftp() as sftp:
            attrs = sftp.listdir_attr(remote_dir)
            entries = [
                SftpEntry(
                    name=a.filename,
                    is_dir=stat.S_ISDIR(a.st_mode or 0),
                    size=int(a.st_size or 0),
                )
                for a in attrs
                if a.filename not in (".", "..")
            ]
            return sorted(entries, key=lambda e: (not e.is_dir, e.name.lower()))

    def pull_file(self, remote_path: str, local_path: str | Path) -> Path:
        """Download a file from iPhone to Windows."""
        dest = Path(local_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with self._open_sftp() as sftp:
            sftp.get(remote_path, str(dest))
        return dest

    def push_file(self, local_path: str | Path, remote_path: str) -> None:
        """Upload a file from Windows to iPhone."""
        src = Path(local_path)
        if not src.is_file():
            raise FileNotFoundError(f"Không tìm thấy file: {src}")
        with self._open_sftp() as sftp:
            sftp.put(str(src), remote_path)

    def make_dir(self, remote_dir: str) -> None:
        """Create a directory on iPhone via SFTP."""
        clean = str(PurePosixPath(remote_dir))
        with self._open_sftp() as sftp:
            sftp.mkdir(clean)
