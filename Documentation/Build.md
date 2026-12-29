# Hướng dẫn Build & Cài đặt (Windows + iPhone `VCamReceiver`)

## 1. Windows VCam Studio (Python 3.10+)

```powershell
cd f:\VibeCoding\Tools\VcamS
pip install -r requirements.txt

# Phase 1: Kiểm tra nhận diện iPhone qua USB
python Windows/phase1_detect.py --once

# Phase 2: Mở cửa sổ Screen Mirroring (chế độ USB usbmuxd port 9500)
python Windows/phase2_mirror.py --usb --port 9500

# Hoặc chế độ lắng nghe TCP LAN
python Windows/phase2_mirror.py --port 9500
```

## 2. iPhone `VCamReceiver` + `BroadcastExtension` (`xtool` trên Windows WSL 2)

Project iOS tại `iPhone/VCamReceiver` được cấu trúc chuẩn **SwiftPM (`Package.swift`) + `xtool.yml`** (iOS 15.0+).

### Quy trình build bằng `xtool` (trong WSL 2 Ubuntu)
1. Cài Ubuntu trên WSL 2 (nếu chưa có): `wsl --install -d Ubuntu`.
2. Cài Swift và `xtool` trong WSL theo hướng dẫn của `xtool-org/xtool`, rồi chạy `xtool setup` với file `Xcode.xip` để thiết lập Darwin Swift SDK.
3. Trỏ vào thư mục `iPhone/VCamReceiver` và build `.ipa`:
   ```bash
   cd /mnt/f/VibeCoding/Tools/VcamS/iPhone/VCamReceiver
   xtool auth login
   xtool dev build
   ```
4. Cài `.ipa` lên iPhone 7 (`iOS 15.8.8`):
   - Dùng **Sideloadly** trên Windows (chọn file `.ipa` vừa build và ký bằng Apple ID), hoặc
   - Dùng **TrollStore** (nếu cài qua Sileo/TrollHelper trên máy đã jailbreak Rootless).
5. Trên iPhone, vào **Settings -> General -> VPN & Device Management** để Trust chứng chỉ developer (nếu cài qua Sideloadly).
