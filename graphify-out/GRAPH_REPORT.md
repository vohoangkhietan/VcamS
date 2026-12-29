# Graph Report - VcamS  (2026-12-30)

## Corpus Check
- 47 files · ~12,167 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: .plist 2, (none) 1, .exe 1)

## Summary
- 602 nodes · 981 edges · 36 communities (14 shown, 22 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 22 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `308d9bc4`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- FileTransferPanel
- ReceiverViewController
- UsbTransport
- phase1_detect.py
- SampleHandler
- RegionSelectionOverlay
- MirrorReceiver
- USB Communication Engine (`usbmuxd` + `pymobiledevice3`)
- xtool.yml
- Hướng dẫn Build & Cài đặt (Windows + iPhone `VCamReceiver`)
- test_engines_phase3_4.py
- base
- CLAUDE.md
- .claude/CLAUDE.md
- Package.swift
- steps
- RemoteControlEngine
- local_drop.py
- mirror_receiver.py
- MediaSourceEngine
- MirrorRemotePanel
- logging
- VCamStudioMainWindow
- test_device_detector.py
- sftp_transfer.py
- panels.py
- pathlib
- VCamStudioLauncher.cs
- VirtualCamMediaPanel
- np_rgb_to_pixmap
- TestUsbDeviceDetector
- TestRemoteControlEngine
- TestProtocol
- TestMirrorReceiver
- TestUsbSftpTransfer

## God Nodes (most connected - your core abstractions)
1. `FileTransferPanel` - 22 edges
2. `SampleHandler` - 16 edges
3. `MirrorRemotePanel` - 15 edges
4. `VCamStudioMainWindow` - 15 edges
5. `UsbDeviceDetector` - 15 edges
6. `MirrorReceiver` - 15 edges
7. `VirtualCamMediaPanel` - 14 edges
8. `RemoteControlEngine` - 14 edges
9. `UsbTransport` - 14 edges
10. `MediaSourceEngine` - 13 edges

## Surprising Connections (you probably didn't know these)
- `VCamStudioMainWindow` --uses--> `MirrorRemotePanel`  [INFERRED]
  Windows/VCamStudio.App/main_window.py → Windows/VCamStudio.App/panels.py
- `VCamStudioMainWindow` --uses--> `VirtualCamMediaPanel`  [INFERRED]
  Windows/VCamStudio.App/main_window.py → Windows/VCamStudio.App/panels.py
- `VCamStudioMainWindow` --uses--> `FileTransferPanel`  [INFERRED]
  Windows/VCamStudio.App/main_window.py → Windows/VCamStudio.App/panels.py
- `VCamStudioMainWindow` --uses--> `DashboardPanel`  [INFERRED]
  Windows/VCamStudio.App/main_window.py → Windows/VCamStudio.App/panels.py
- `VCamStudioMainWindow` --uses--> `DeviceManagerPanel`  [INFERRED]
  Windows/VCamStudio.App/main_window.py → Windows/VCamStudio.App/panels.py

## Import Cycles
- None detected.

## Communities (36 total, 22 thin omitted)

### Community 1 - "ReceiverViewController"
Cohesion: 0.11
Nodes (7): CoreImage, Foundation, AppDelegate, ReceiverViewController, Network, ReplayKit, UIKit

### Community 2 - "UsbTransport"
Cohesion: 0.07
Nodes (4): BaseTransport, TransportState, TransportStatus, UsbTransport

### Community 3 - "phase1_detect.py"
Cohesion: 0.06
Nodes (12): _classify_pairing_exception(), _close_maybe_async(), run_async(), UsbDeviceDetector, IOSDeviceInfo, PairingStatus, _maybe_await(), UsbAfcFileTransfer (+4 more)

### Community 5 - "RegionSelectionOverlay"
Cohesion: 0.08
Nodes (5): CaptureRegion, ScreenCaptureEngine, _enum_cb(), WindowInfo, RegionSelectionOverlay

### Community 6 - "MirrorReceiver"
Cohesion: 0.10
Nodes (5): _Bridge, main(), MirrorWindow, MirrorReceiver, MirrorStats

### Community 7 - "USB Communication Engine (`usbmuxd` + `pymobiledevice3`)"
Cohesion: 0.25
Nodes (6): Kiểm tra thủ công Phase 1, Nguyên lý hoạt động, USB Communication Engine (`usbmuxd` + `pymobiledevice3`), Chạy kiểm tra Phase 1 (USB Device Detection), Trạng thái hiện tại, Windows VCam Studio + iPhone Remote Control System

### Community 8 - "xtool.yml"
Cohesion: 0.25
Nodes (7): bundleID, extensions, infoPath, product, infoPath, product, version

### Community 9 - "Hướng dẫn Build & Cài đặt (Windows + iPhone `VCamReceiver`)"
Cohesion: 0.40
Nodes (4): 1. Windows VCam Studio (Python 3.10+), 2. iPhone `VCamReceiver` + `BroadcastExtension` (`xtool` trên Windows WSL 2), Hướng dẫn Build & Cài đặt (Windows + iPhone `VCamReceiver`), Quy trình build bằng `xtool` (trong WSL 2 Ubuntu)

### Community 11 - "base"
Cohesion: 0.07
Nodes (32): APPLICATION_EXTENSION_API_ONLY, GENERATE_INFOPLIST_FILE, IPHONEOS_DEPLOYMENT_TARGET, ONLY_ACTIVE_ARCH, PRODUCT_BUNDLE_IDENTIFIER, SWIFT_VERSION, TARGETED_DEVICE_FAMILY, info (+24 more)

### Community 15 - "steps"
Cohesion: 0.11
Nodes (17): runs-on, steps, jobs, build-ipa, name, on, push, workflow_dispatch (+9 more)

### Community 16 - "RemoteControlEngine"
Cohesion: 0.10
Nodes (4): ControlMode, map_widget_to_normalized(), NormalizedPoint, RemoteControlEngine

### Community 17 - "local_drop.py"
Cohesion: 0.10
Nodes (5): get_lan_ip(), LocalDropServer, do_POST(), _parse_multipart_file(), _sanitize_filename()

### Community 18 - "mirror_receiver.py"
Cohesion: 0.07
Nodes (10): FrameProcessor, ProcessedFrame, ProcessingConfig, decode_header(), encode_packet(), MessageType, Packet, decode_frame_payload() (+2 more)

### Community 22 - "VCamStudioMainWindow"
Cohesion: 0.18
Nodes (3): VCamStudioMainWindow, DashboardPanel, DeviceManagerPanel

## Knowledge Gaps
- **4 isolated node(s):** `CoreImage`, `Foundation`, `Network`, `PackageDescription`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 294 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **22 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `run_async()` connect `phase1_detect.py` to `UsbTransport`?**
  _High betweenness centrality (0.079) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `VCamStudioMainWindow` (e.g. with `DashboardPanel` and `DeviceManagerPanel`) actually correct?**
  _`VCamStudioMainWindow` has 5 INFERRED edges - model-reasoned connections that need verification._
- **What connects `CoreImage`, `Foundation`, `Network` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `ReceiverViewController` be split into smaller, more focused modules?**
  _Cohesion score 0.11428571428571428 - nodes in this community are weakly interconnected._
- **Why does `SampleHandler` connect `SampleHandler` to `ReceiverViewController`?**
  _High betweenness centrality (0.064) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `UsbDeviceDetector` (e.g. with `IOSDeviceInfo` and `PairingStatus`) actually correct?**
  _`UsbDeviceDetector` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `UsbTransport` be split into smaller, more focused modules?**
  _Cohesion score 0.06755260243632337 - nodes in this community are weakly interconnected._