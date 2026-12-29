"""Phase 1 CLI tool: Detect iPhone over Lightning USB, inspect iOS/pairing/services."""

import argparse
from dataclasses import asdict
import json
import logging
import sys
import time
from pathlib import Path
from typing import Dict, Set

# Ensure Windows/ is importable when running from repo root
WINDOWS_DIR = Path(__file__).resolve().parent
if str(WINDOWS_DIR) not in sys.path:
    sys.path.insert(0, str(WINDOWS_DIR))

from DeviceManager import IOSDeviceInfo, UsbDeviceDetector  # noqa: E402


def format_device_report(device: IOSDeviceInfo) -> str:
    """Format an IOSDeviceInfo instance for readable terminal output."""
    lines = [
        f"  UDID           : {device.udid}",
        f"  Device Name    : {device.device_name or 'N/A'}",
        f"  Model          : {device.product_type or 'N/A'} ({device.hardware_model or 'N/A'})",
        f"  iOS Version    : {device.product_version or 'N/A'} (Build {device.build_version or 'N/A'})",
        f"  CPU Arch       : {device.cpu_architecture or 'N/A'}",
        f"  Connection     : {device.connection_type} (device_id={device.device_id})",
        f"  Pairing Status : {device.pairing_status.value} - {device.pairing_detail}",
    ]
    if device.usb_service_probes:
        services_str = ", ".join(
            f"{name}={'OK' if ok else 'NO'}"
            for name, ok in device.usb_service_probes.items()
        )
        lines.append(f"  Service Probes : {services_str}")
    if device.raw_error:
        lines.append(f"  Error Detail   : {device.raw_error}")
    return "\n".join(lines)


def scan_once(detector: UsbDeviceDetector, as_json: bool = False) -> int:
    """Scan once and print all attached USB iOS devices."""
    devices = detector.list_usb_devices()
    if as_json:
        payload = [asdict(d) for d in devices]
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0 if devices else 2

    if not devices:
        print("[Phase 1] Không phát hiện thiết bị iOS nào qua USB Lightning.")
        print("  -> Hãy cắm iPhone vào PC bằng cáp Lightning và mở khóa màn hình.")
        return 2

    print(f"[Phase 1] Phát hiện {len(devices)} thiết bị iOS qua USB:")
    for idx, dev in enumerate(devices, start=1):
        print(f"\n--- Thiết bị #{idx} ---")
        print(format_device_report(dev))
    return 0


def watch_devices(detector: UsbDeviceDetector, interval: float = 1.5) -> int:
    """Continuously monitor USB connect/disconnect events."""
    print("[Phase 1] Đang theo dõi sự kiện cắm/rút iPhone qua USB (Ctrl+C để dừng)...")
    known: Dict[str, IOSDeviceInfo] = {}

    try:
        while True:
            current_list = detector.list_usb_devices()
            current_map: Dict[str, IOSDeviceInfo] = {d.udid: d for d in current_list}

            added: Set[str] = set(current_map.keys()) - set(known.keys())
            removed: Set[str] = set(known.keys()) - set(current_map.keys())

            for udid in sorted(added):
                print(f"\n[+] Đã cắm thiết bị mới ({udid}):")
                print(format_device_report(current_map[udid]))

            for udid in sorted(removed):
                prev_name = known[udid].device_name or udid
                print(f"\n[-] Đã rút thiết bị: {prev_name} ({udid})")

            known = current_map
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n[Phase 1] Đã dừng theo dõi USB.")
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Windows VCam Studio - Phase 1 USB Device Detection"
    )
    parser.add_argument(
        "--watch",
        action="store_true",
        help="Theo dõi liên tục sự kiện cắm/rút iPhone qua USB.",
    )
    parser.add_argument(
        "--pair",
        action="store_true",
        help="Tự động gửi yêu cầu Pair/Trust nếu thiết bị chưa được ghép đôi.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Xuất kết quả dạng JSON (chỉ áp dụng khi chạy quét một lần).",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Hiển thị log chi tiết.",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    detector = UsbDeviceDetector(autopair=args.pair)
    try:
        if args.watch:
            return watch_devices(detector)
        return scan_once(detector, as_json=args.json)
    except RuntimeError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
