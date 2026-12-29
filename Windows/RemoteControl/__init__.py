"""RemoteControl package for Windows VCam Studio."""

from .input_mapper import (
    ControlMode,
    NormalizedPoint,
    RemoteControlEngine,
    map_widget_to_normalized,
)

__all__ = [
    "ControlMode",
    "NormalizedPoint",
    "RemoteControlEngine",
    "map_widget_to_normalized",
]
