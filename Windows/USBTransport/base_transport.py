"""Unified transport interface shared by UsbTransport and WifiTransport."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class TransportState(str, Enum):
    """Lifecycle states for a bidirectional transport link."""

    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    RECONNECTING = "reconnecting"
    ERROR = "error"


@dataclass
class TransportStatus:
    """Snapshot of a transport's current state and diagnostics."""

    transport_name: str
    state: TransportState
    target_id: Optional[str] = None
    target_port: Optional[int] = None
    last_error: Optional[str] = None
    bytes_sent: int = 0
    bytes_received: int = 0


class BaseTransport(ABC):
    """Abstract base class defining the unified transport contract."""

    @abstractmethod
    def connect(self) -> bool:
        """Establish the transport connection."""

    @abstractmethod
    def disconnect(self) -> None:
        """Close the transport connection cleanly."""

    @abstractmethod
    def send(self, data: bytes) -> int:
        """Send raw bytes over the transport and return bytes written."""

    @abstractmethod
    def receive(self, num_bytes: int, timeout: Optional[float] = None) -> bytes:
        """Receive up to num_bytes from the transport."""

    @abstractmethod
    def get_status(self) -> TransportStatus:
        """Return current transport status and counters."""

    @abstractmethod
    def reconnect(self) -> bool:
        """Tear down and re-establish the transport connection."""
