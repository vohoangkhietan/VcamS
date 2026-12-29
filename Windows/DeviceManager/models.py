"""Data models for iOS USB device detection and diagnostics."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional


class PairingStatus(str, Enum):
    """Represents the trust/pairing state between Windows host and iPhone."""

    PAIRED = "paired"
    UNPAIRED = "unpaired"
    USER_DENIED_TRUST = "user_denied_trust"
    PASSCODE_LOCKED = "passcode_locked"
    UNKNOWN = "unknown"
    ERROR = "error"


@dataclass
class IOSDeviceInfo:
    """Structured metadata collected from a connected iOS device via usbmuxd/lockdownd."""

    udid: str
    connection_type: str
    device_id: Optional[int] = None
    device_name: Optional[str] = None
    product_type: Optional[str] = None
    product_version: Optional[str] = None
    build_version: Optional[str] = None
    cpu_architecture: Optional[str] = None
    hardware_model: Optional[str] = None
    pairing_status: PairingStatus = PairingStatus.UNKNOWN
    pairing_detail: str = ""
    usb_service_probes: Dict[str, bool] = field(default_factory=dict)
    raw_error: Optional[str] = None

    @property
    def is_ready_for_usb_tunnel(self) -> bool:
        """Return True when the device is paired and reachable over lockdownd."""
        return self.pairing_status == PairingStatus.PAIRED and self.raw_error is None
