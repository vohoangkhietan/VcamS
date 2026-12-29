"""Launch script for Windows VCam Studio Desktop Application."""

import importlib.util
import logging
import sys
from pathlib import Path

from PyQt5.QtWidgets import QApplication

WINDOWS_DIR = Path(__file__).resolve().parent
BASE_DIR = Path(getattr(sys, "_MEIPASS", WINDOWS_DIR))
for p in (WINDOWS_DIR, BASE_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))


def _load_app_package():
    app_dir = BASE_DIR / "VCamStudio.App"
    if not app_dir.exists():
        app_dir = WINDOWS_DIR / "VCamStudio.App"
    spec = importlib.util.spec_from_file_location(
        "VCamStudioApp",
        app_dir / "__init__.py",
        submodule_search_locations=[str(app_dir)],
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["VCamStudioApp"] = module
    spec.loader.exec_module(module)
    return module


def main() -> int:
    logging.basicConfig(level=logging.INFO)
    app = QApplication(sys.argv)
    pkg = _load_app_package()
    window = pkg.VCamStudioMainWindow()
    window.show()
    return app.exec_()


if __name__ == "__main__":
    raise SystemExit(main())
