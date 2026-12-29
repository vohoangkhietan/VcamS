"""DeviceManager package for discovering and inspecting iOS devices over USB."""

from .device_detector import UsbDeviceDetector
from .models import IOSDeviceInfo, PairingStatus

__all__ = ["IOSDeviceInfo", "PairingStatus", "UsbDeviceDetector"]
