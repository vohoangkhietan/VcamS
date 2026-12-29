"""USB file transfer between Windows and iPhone over Apple AFC (com.apple.afc)."""

import inspect
import logging
from pathlib import Path
from typing import Any, List, Optional

from DeviceManager.device_detector import _close_maybe_async, run_async

logger = logging.getLogger(__name__)


async def _maybe_await(val: Any) -> Any:
    if inspect.isawaitable(val):
        return await val
    return val


class UsbAfcFileTransfer:
    """Reads and writes files in the iPhone media/AFC sandbox over USB Lightning."""

    def __init__(self, udid: Optional[str] = None) -> None:
        self.udid = udid

    def list_dir(self, remote_dir: str = "/") -> List[str]:
        """List files and folders inside an AFC directory (e.g. '/DCIM')."""
        return run_async(self._list_dir_async(remote_dir))

    def pull_file(self, remote_path: str, local_path: str | Path) -> Path:
        """Download a file from iPhone to Windows."""
        return run_async(self._pull_file_async(remote_path, Path(local_path)))

    def push_file(self, local_path: str | Path, remote_path: str) -> None:
        """Upload a file from Windows to iPhone AFC directory."""
        run_async(self._push_file_async(Path(local_path), remote_path))

    async def _open_afc(self) -> tuple[Any, Any]:
        from pymobiledevice3.lockdown import create_using_usbmux
        from pymobiledevice3.services.afc import AfcService

        lockdown = await create_using_usbmux(
            serial=self.udid,
            autopair=False,
            connection_type="USB",
        )
        afc = AfcService(lockdown)
        if hasattr(afc, "connect"):
            await _maybe_await(afc.connect())
        return lockdown, afc

    async def _list_dir_async(self, remote_dir: str) -> List[str]:
        lockdown, afc = await self._open_afc()
        try:
            entries = await _maybe_await(afc.listdir(remote_dir))
            return sorted(str(e) for e in entries if e not in (".", ".."))
        finally:
            await _close_maybe_async(afc)
            await _close_maybe_async(lockdown)

    async def _pull_file_async(self, remote_path: str, local_path: Path) -> Path:
        local_path.parent.mkdir(parents=True, exist_ok=True)
        lockdown, afc = await self._open_afc()
        try:
            data = await _maybe_await(afc.get_file_contents(remote_path))
            local_path.write_bytes(data)
            logger.info("Đã tải file từ iPhone (%s) -> %s", remote_path, local_path)
            return local_path
        finally:
            await _close_maybe_async(afc)
            await _close_maybe_async(lockdown)

    async def _push_file_async(self, local_path: Path, remote_path: str) -> None:
        if not local_path.is_file():
            raise FileNotFoundError(f"Không tìm thấy file nguồn: {local_path}")
        lockdown, afc = await self._open_afc()
        try:
            await _maybe_await(afc.set_file_contents(remote_path, local_path.read_bytes()))
            logger.info("Đã gửi file %s -> iPhone (%s)", local_path, remote_path)
        finally:
            await _close_maybe_async(afc)
            await _close_maybe_async(lockdown)
