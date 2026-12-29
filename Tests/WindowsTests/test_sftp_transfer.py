"""Unit tests for UsbSftpTransfer over mocked usbmuxd + paramiko."""

import stat
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

WINDOWS_DIR = Path(__file__).resolve().parents[2] / "Windows"
if str(WINDOWS_DIR) not in sys.path:
    sys.path.insert(0, str(WINDOWS_DIR))

from FileTransfer import UsbSftpTransfer  # noqa: E402


class TestUsbSftpTransfer(unittest.TestCase):
    """Verify On My iPhone discovery and directory listing via SFTP."""

    def test_find_on_my_iphone_and_list_dir(self) -> None:
        fake_sftp = MagicMock()
        fake_sftp.listdir.return_value = ["UUID-OTHER", "UUID-FILES"]

        def _stat_side_effect(path: str):
            if path.endswith("UUID-FILES/File Provider Storage"):
                return SimpleNamespace(st_mode=stat.S_IFDIR | 0o755)
            raise IOError("Not found")

        fake_sftp.stat.side_effect = _stat_side_effect
        fake_sftp.listdir_attr.return_value = [
            SimpleNamespace(filename="notes.txt", st_mode=stat.S_IFREG | 0o644, st_size=128),
            SimpleNamespace(filename="Downloads", st_mode=stat.S_IFDIR | 0o755, st_size=0),
        ]

        fake_ssh = MagicMock()
        fake_ssh.open_sftp.return_value = fake_sftp
        fake_usb = MagicMock()
        fake_usb.connect.return_value = True
        fake_usb._sock = MagicMock()

        with patch("FileTransfer.sftp_transfer.UsbTransport", return_value=fake_usb), patch(
            "FileTransfer.sftp_transfer.paramiko.SSHClient", return_value=fake_ssh
        ):
            sftp = UsbSftpTransfer(udid="UDID-1", username="mobile", password="alpine")
            found = sftp.find_on_my_iphone_dir()
            self.assertEqual(
                found, "/var/mobile/Containers/Shared/AppGroup/UUID-FILES/File Provider Storage"
            )
            entries = sftp.list_dir(found)
            self.assertEqual([e.name for e in entries], ["Downloads", "notes.txt"])
            self.assertTrue(entries[0].is_dir)
            self.assertFalse(entries[1].is_dir)


if __name__ == "__main__":
    unittest.main()
