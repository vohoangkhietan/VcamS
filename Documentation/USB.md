# USB Communication Engine (`usbmuxd` + `pymobiledevice3`)

## Nguyên lý hoạt động
1. Trên Windows, **Apple Mobile Device Service (AMDS)** chạy nền và mở `usbmuxd` tại `127.0.0.1:27015`.
2. `Windows/DeviceManager/device_detector.py` dùng `pymobiledevice3.usbmux.list_devices()` để liệt kê iPhone đang cắm qua cáp Lightning (lọc `connection_type == "USB"`, không nhầm lẫn với USB tethering).
3. Với mỗi thiết bị, `create_using_usbmux()` kết nối tới `lockdownd` để đọc:
   - `DeviceName`, `ProductType`, `ProductVersion`, `BuildVersion`, `CPUArchitecture`, `HardwareModel`.
   - Trạng thái Pairing/Trust (`PAIRED`, `UNPAIRED`, `USER_DENIED_TRUST`, `PASSCODE_LOCKED`).
4. Kiểm tra các dịch vụ khả dụng: `com.apple.afc`, `com.apple.mobile.installation_proxy`, và probe cổng SSH (`22`, `44`) qua `usbmuxd` port forwarding để nhận diện môi trường jailbreak Rootless có sẵn OpenSSH.

## Kiểm tra thủ công Phase 1
```powershell
# Quét thiết bị một lần
python Windows/phase1_detect.py --once

# Gửi yêu cầu Trust/Pair nếu chưa ghép đôi
python Windows/phase1_detect.py --pair

# Theo dõi cắm/rút cáp liên tục
python Windows/phase1_detect.py --watch
```
