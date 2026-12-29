"""Unified binary framing protocol shared between Windows VCam Studio and iPhone."""

from dataclasses import dataclass
from enum import IntEnum
import struct
import time
from typing import Tuple

MAGIC = b"VC"
PROTOCOL_VERSION = 1
HEADER_FORMAT = "!2sBBQIQdI"
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)
MAX_PAYLOAD_BYTES = 16 * 1024 * 1024  # 16 MB safety cap per frame/packet


class MessageType(IntEnum):
    """Protocol message types matching the system specification."""

    HELLO = 0x01
    AUTH = 0x02
    CONNECTED = 0x03
    DEVICE_INFO = 0x04
    FRAME = 0x10
    TOUCH = 0x20
    SWIPE = 0x21
    DRAG = 0x22
    KEYBOARD = 0x23
    NAVIGATION = 0x24
    COMMAND_RESULT = 0x25
    PING = 0x30
    PONG = 0x31
    HEARTBEAT = 0x32
    DISCONNECT = 0xFE
    ERROR = 0xFF


@dataclass
class Packet:
    """Decoded protocol packet."""

    msg_type: MessageType
    message_id: int
    session_id: int
    timestamp: float
    payload: bytes
    version: int = PROTOCOL_VERSION


def encode_packet(
    msg_type: MessageType,
    payload: bytes = b"",
    message_id: int = 0,
    session_id: int = 0,
    timestamp: float | None = None,
    version: int = PROTOCOL_VERSION,
) -> bytes:
    """Serialize a Packet into length-prefixed binary bytes."""
    if len(payload) > MAX_PAYLOAD_BYTES:
        raise ValueError(f"Payload quá lớn ({len(payload)} bytes > {MAX_PAYLOAD_BYTES})")
    ts = time.time() if timestamp is None else timestamp
    header = struct.pack(
        HEADER_FORMAT,
        MAGIC,
        version,
        int(msg_type),
        len(payload),
        message_id,
        session_id,
        ts,
        0,
    )
    return header + payload


def decode_header(header_bytes: bytes) -> Tuple[int, MessageType, int, int, int, float]:
    """Parse the fixed 32-byte header and return (version, msg_type, payload_len, msg_id, session_id, ts)."""
    if len(header_bytes) != HEADER_SIZE:
        raise ValueError(f"Header phải đúng {HEADER_SIZE} bytes, nhận {len(header_bytes)}")
    magic, version, raw_type, payload_len, msg_id, session_id, ts, _reserved = struct.unpack(
        HEADER_FORMAT, header_bytes
    )
    if magic != MAGIC:
        raise ValueError(f"Sai magic header: {magic!r}")
    if payload_len > MAX_PAYLOAD_BYTES:
        raise ValueError(f"Payload length vượt giới hạn an toàn: {payload_len}")
    return version, MessageType(raw_type), payload_len, msg_id, session_id, ts
