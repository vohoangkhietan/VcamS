"""ScreenCapture package for Windows VCam Studio."""

from .capture_engine import CaptureRegion, ScreenCaptureEngine, WindowInfo
from .region_overlay import RegionSelectionOverlay

__all__ = [
    "CaptureRegion",
    "RegionSelectionOverlay",
    "ScreenCaptureEngine",
    "WindowInfo",
]
