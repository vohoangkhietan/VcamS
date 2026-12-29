"""Protocol package for Windows VCam Studio."""

from .packet import (
    HEADER_SIZE,
    MAGIC,
    PROTOCOL_VERSION,
    MessageType,
    Packet,
    decode_header,
    encode_packet,
)

__all__ = [
    "HEADER_SIZE",
    "MAGIC",
    "MessageType",
    "PROTOCOL_VERSION",
    "Packet",
    "decode_header",
    "encode_packet",
]
