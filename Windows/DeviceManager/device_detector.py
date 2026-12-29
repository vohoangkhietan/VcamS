"""USB iOS device discovery and lockdownd/usbmuxd inspection."""

import asyncio
import inspect
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Coroutine, Dict, List, Optional, TypeVar

from .models import IOSDeviceInfo, PairingStatus

logger = logging.getLogger(__name__)
T = TypeVar("T")


def run_async(coro: Coroutine[Any, Any, T]) -> T:
    """Execute an async coroutine safely from synchronous code."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


async def _close_maybe_async(obj: Any) -> None:
    """Close a resource whether its close() method is sync or async."""
    if obj is None or not hasattr(obj, "close"):
        return
    try:
        res = obj.close()
        if inspect.isawaitable(res):
            await res
    except Exception:
        pass


def _classify_pairing_exception(exc: Exception) -> tuple[PairingStatus, str]:
    """Map pymobiledevice3 exceptions to a normalized PairingStatus."""
    name = type(exc).__name__
    msg = str(exc)
    lower = f"{name} {msg}".lower()

    if "userdenied" in lower or "denied" in lower:
        return PairingStatus.USER_DENIED_TRUST, "Người dùng đã từ chối Trust trên iPhone."
    if "password" in lower or "passcode" in lower or "locked" in lower:
        return PairingStatus.PASSCODE_LOCKED, "iPhone đang khóa mật mã, cần mở khóa để Trust/Pair."
    if "invalidhostid" in lower or "pairing" in lower or "notpaired" in lower:
        return PairingStatus.UNPAIRED, "Thiết bị chưa được ghép đôi (Trust) với máy Windows này."
    return PairingStatus.ERROR, f"{name}: {msg}"


class UsbDeviceDetector:
    """Discovers connected iOS devices via Apple usbmuxd and reads device capabilities."""

    def __init__(self, autopair: bool = False) -> None:
        self.autopair = autopair

    def list_usb_devices(self) -> List[IOSDeviceInfo]:
        """Enumerate all iOS devices currently attached over USB."""
        return run_async(self._list_usb_devices_async())

    async def _list_usb_devices_async(self) -> List[IOSDeviceInfo]:
        try:
            from pymobiledevice3 import usbmux
        except ImportError as exc:
            raise RuntimeError(
                "Chưa cài đặt pymobiledevice3. Hãy chạy: pip install pymobiledevice3"
            ) from exc

        devices: List[IOSDeviceInfo] = []
        try:
            mux_devices = await usbmux.list_devices()
        except Exception as exc:
            logger.error("Không thể kết nối tới usbmuxd (Apple Mobile Device Service): %s", exc)
            raise RuntimeError(
                "Không thể truy vấn usbmuxd. Kiểm tra Apple Mobile Device Service đã chạy chưa."
            ) from exc

        for mux_dev in mux_devices:
            conn_type = getattr(mux_dev, "connection_type", "USB")
            if str(conn_type).upper() != "USB":
                continue
            info = await self._inspect_device_async(
                udid=mux_dev.serial,
                device_id=getattr(mux_dev, "device_id", None),
                connection_type=str(conn_type),
                mux_device=mux_dev,
            )
            devices.append(info)

        return devices

    def inspect_device(
        self,
        udid: str,
        device_id: Optional[int] = None,
        connection_type: str = "USB",
        mux_device: Optional[object] = None,
    ) -> IOSDeviceInfo:
        """Read lockdownd metadata, pairing status, and service availability for one device."""
        return run_async(
            self._inspect_device_async(
                udid=udid,
                device_id=device_id,
                connection_type=connection_type,
                mux_device=mux_device,
            )
        )

    async def _inspect_device_async(
        self,
        udid: str,
        device_id: Optional[int] = None,
        connection_type: str = "USB",
        mux_device: Optional[object] = None,
    ) -> IOSDeviceInfo:
        from pymobiledevice3.lockdown import create_using_usbmux

        info = IOSDeviceInfo(
            udid=udid,
            connection_type=connection_type,
            device_id=device_id,
        )

        lockdown = None
        try:
            lockdown = await create_using_usbmux(
                serial=udid,
                autopair=self.autopair,
                connection_type="USB",
            )
            all_values = getattr(lockdown, "all_values", {}) or {}
            info.device_name = all_values.get("DeviceName") or getattr(lockdown, "device_name", None)
            info.product_type = all_values.get("ProductType") or getattr(lockdown, "product_type", None)
            info.product_version = all_values.get("ProductVersion") or getattr(lockdown, "product_version", None)
            info.build_version = all_values.get("BuildVersion")
            info.cpu_architecture = all_values.get("CPUArchitecture")
            info.hardware_model = all_values.get("HardwareModel")
            info.pairing_status = PairingStatus.PAIRED
            info.pairing_detail = "Đã tin cậy (Trusted) và ghép đôi thành công qua usbmuxd."
            info.usb_service_probes = await self._probe_services_async(lockdown, mux_device)
        except Exception as exc:
            status, detail = _classify_pairing_exception(exc)
            info.pairing_status = status
            info.pairing_detail = detail
            info.raw_error = f"{type(exc).__name__}: {exc}"
            logger.warning("Kiểm tra thiết bị %s gặp lỗi pairing/lockdown: %s", udid, info.raw_error)
        finally:
            await _close_maybe_async(lockdown)

        return info

    async def _probe_services_async(
        self, lockdown: Any, mux_device: Optional[Any]
    ) -> Dict[str, bool]:
        """Probe standard Apple services and common jailbreak SSH ports via usbmuxd."""
        probes: Dict[str, bool] = {
            "lockdownd": True,
            "afc": False,
            "installation_proxy": False,
            "ssh_port_22": False,
            "ssh_port_44": False,
        }

        for svc_name, key in (
            ("com.apple.afc", "afc"),
            ("com.apple.mobile.installation_proxy", "installation_proxy"),
        ):
            svc = None
            try:
                svc = await lockdown.start_lockdown_service(svc_name)
                probes[key] = True
            except Exception:
                probes[key] = False
            finally:
                await _close_maybe_async(svc)

        if mux_device is not None and hasattr(mux_device, "connect"):
            for port, key in ((22, "ssh_port_22"), (44, "ssh_port_44")):
                sock = None
                try:
                    sock = await mux_device.connect(port)
                    probes[key] = True
                except Exception:
                    probes[key] = False
                finally:
                    await _close_maybe_async(sock)

        return probes
