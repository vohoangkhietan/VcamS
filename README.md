# Windows VCam Studio + iPhone Remote Control System

Hệ thống truyền hình ảnh/video từ Windows sang iPhone và phản chiếu/điều khiển iPhone từ Windows qua kết nối ưu tiên **USB Lightning (`usbmuxd`)** và dự phòng **Wi-Fi LAN**.

## Trạng thái hiện tại
- **Phase 0:** Hoàn thành báo cáo khả thi & kiến trúc hệ thống.
- **Phase 1:** Triển khai `DeviceManager` & `USBTransport` cơ bản để phát hiện iPhone qua Lightning, đọc thông tin thiết bị, kiểm tra pairing/trust và các dịch vụ khả dụng.

## Chạy kiểm tra Phase 1 (USB Device Detection)

```powershell
# Quét một lần các thiết bị iOS đang cắm USB
python Windows/phase1_detect.py --once

# Theo dõi cắm/rút thiết bị theo thời gian thực
python Windows/phase1_detect.py --watch
```

Xem chi tiết kiến trúc USB tại [Documentation/USB.md](Documentation/USB.md).
