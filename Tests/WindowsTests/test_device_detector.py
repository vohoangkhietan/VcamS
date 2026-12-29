"""Unit tests for Phase 1 DeviceManager and UsbTransport."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

WINDOWS_DIR = Path(__file__).resolve().parents[2] / "Windows"
if str(WINDOWS_DIR) not in sys.path:
    sys.path.insert(0, str(WINDOWS_DIR))

from DeviceManager import PairingStatus, UsbDeviceDetector  # noqa: E402
from USBTransport import TransportState, UsbTransport  # noqa: E402


class TestUsbDeviceDetector(unittest.TestCase):
    """Verify USB enumeration and pairing status mapping without requiring hardware."""

    def test_list_usb_devices_filters_non_usb_and_reads_info(self) -> None:
        usb_mux = SimpleNamespace(
            serial="UDID-USB-1",
            connection_type="USB",
            device_id=7,
            connect=AsyncMock(side_effect=OSError("Connection refused")),
        )
        wifi_mux = SimpleNamespace(serial="UDID-WIFI-2", connection_type="Network", device_id=8)

        fake_lockdown = MagicMock()
        fake_lockdown.all_values = {
            "DeviceName": "iPhone 7 Lab",
            "ProductType": "iPhone9,3",
            "ProductVersion": "15.8.3",
            "BuildVersion": "19H386",
            "CPUArchitecture": "arm64",
            "HardwareModel": "D101AP",
        }
        fake_svc = MagicMock()
        fake_lockdown.start_lockdown_service = AsyncMock(return_value=fake_svc)
        fake_lockdown.close = AsyncMock()

        with patch(
            "pymobiledevice3.usbmux.list_devices",
            new=AsyncMock(return_value=[usb_mux, wifi_mux]),
        ), patch(
            "pymobiledevice3.lockdown.create_using_usbmux",
            new=AsyncMock(return_value=fake_lockdown),
        ):
            detector = UsbDeviceDetector(autopair=False)
            devices = detector.list_usb_devices()

        self.assertEqual(len(devices), 1)
        dev = devices[0]
        self.assertEqual(dev.udid, "UDID-USB-1")
        self.assertEqual(dev.product_type, "iPhone9,3")
        self.assertEqual(dev.product_version, "15.8.3")
        self.assertEqual(dev.cpu_architecture, "arm64")
        self.assertEqual(dev.pairing_status, PairingStatus.PAIRED)
        self.assertTrue(dev.is_ready_for_usb_tunnel)
        self.assertTrue(dev.usb_service_probes["afc"])
        self.assertFalse(dev.usb_service_probes["ssh_port_22"])

    def test_unpaired_exception_maps_to_unpaired_status(self) -> None:
        class InvalidHostIDError(Exception):
            pass

        usb_mux = SimpleNamespace(serial="UDID-UNPAIRED", connection_type="USB", device_id=3)
        with patch(
            "pymobiledevice3.usbmux.list_devices",
            new=AsyncMock(return_value=[usb_mux]),
        ), patch(
            "pymobiledevice3.lockdown.create_using_usbmux",
            new=AsyncMock(side_effect=InvalidHostIDError("InvalidHostID")),
        ):
            detector = UsbDeviceDetector(autopair=False)
            devices = detector.list_usb_devices()

        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0].pairing_status, PairingStatus.UNPAIRED)
        self.assertFalse(devices[0].is_ready_for_usb_tunnel)


class TestUsbTransport(unittest.TestCase):
    """Verify UsbTransport lifecycle and send/receive behavior with mocked socket."""

    def test_connect_send_receive_disconnect(self) -> None:
        mock_sock = MagicMock()
        mock_sock.gettimeout.return_value = 5.0
        mock_sock.recv.return_value = b"PONG"
        mux_dev = SimpleNamespace(
            serial="UDID-1",
            connection_type="USB",
            connect=AsyncMock(return_value=mock_sock),
        )

        transport = UsbTransport(udid="UDID-1", remote_port=5555)
        with patch(
            "pymobiledevice3.usbmux.list_devices",
            new=AsyncMock(return_value=[mux_dev]),
        ):
            self.assertTrue(transport.connect())

        self.assertEqual(transport.get_status().state, TransportState.CONNECTED)
        self.assertEqual(transport.send(b"PING"), 4)
        self.assertEqual(transport.receive(4), b"PONG")

        status = transport.get_status()
        self.assertEqual(status.bytes_sent, 4)
        self.assertEqual(status.bytes_received, 4)

        transport.disconnect()
        self.assertEqual(transport.get_status().state, TransportState.DISCONNECTED)


if __name__ == "__main__":
    unittest.main()
