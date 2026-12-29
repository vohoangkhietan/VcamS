# Graph Report - VcamS  (2026-12-30)

## Corpus Check
- 27 files · ~5,650 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 3 file(s) not represented in the graph (top: .plist 2, (none) 1)

## Summary
- 308 nodes · 463 edges · 16 communities (12 shown, 4 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 11 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- phase1_detect.py
- ReceiverViewController
- UsbTransport
- phase2_mirror.py
- SampleHandler
- packet.py
- MirrorReceiver
- USB Communication Engine (`usbmuxd` + `pymobiledevice3`)
- xtool.yml
- Hướng dẫn Build & Cài đặt (Windows + iPhone `VCamReceiver`)
- test_device_detector.py
- base
- CLAUDE.md
- .claude/CLAUDE.md
- Package.swift
- steps

## God Nodes (most connected - your core abstractions)
1. `SampleHandler` - 16 edges
2. `UsbDeviceDetector` - 15 edges
3. `MirrorReceiver` - 15 edges
4. `UsbTransport` - 14 edges
5. `IOSDeviceInfo` - 12 edges
6. `BaseTransport` - 12 edges
7. `base` - 10 edges
8. `run_async()` - 9 edges
9. `PairingStatus` - 8 edges
10. `MirrorWindow` - 8 edges

## Surprising Connections (you probably didn't know these)
- `UsbDeviceDetector` --uses--> `IOSDeviceInfo`  [INFERRED]
  Windows/DeviceManager/device_detector.py → Windows/DeviceManager/models.py
- `UsbDeviceDetector` --uses--> `PairingStatus`  [INFERRED]
  Windows/DeviceManager/device_detector.py → Windows/DeviceManager/models.py
- `main()` --calls--> `UsbDeviceDetector`  [EXTRACTED]
  Windows/phase1_detect.py → Windows/DeviceManager/device_detector.py
- `scan_once()` --references--> `UsbDeviceDetector`  [EXTRACTED]
  Windows/phase1_detect.py → Windows/DeviceManager/device_detector.py
- `watch_devices()` --references--> `UsbDeviceDetector`  [EXTRACTED]
  Windows/phase1_detect.py → Windows/DeviceManager/device_detector.py

## Import Cycles
- None detected.

## Communities (16 total, 4 thin omitted)

### Community 0 - "phase1_detect.py"
Cohesion: 0.09
Nodes (6): _classify_pairing_exception(), _close_maybe_async(), run_async(), UsbDeviceDetector, IOSDeviceInfo, PairingStatus

### Community 1 - "ReceiverViewController"
Cohesion: 0.11
Nodes (7): CoreImage, Foundation, AppDelegate, ReceiverViewController, Network, ReplayKit, UIKit

### Community 2 - "UsbTransport"
Cohesion: 0.07
Nodes (4): BaseTransport, TransportState, TransportStatus, UsbTransport

### Community 3 - "phase2_mirror.py"
Cohesion: 0.11
Nodes (7): format_device_report(), main(), scan_once(), watch_devices(), _Bridge, main(), MirrorWindow

### Community 5 - "packet.py"
Cohesion: 0.19
Nodes (4): decode_header(), encode_packet(), MessageType, Packet

### Community 6 - "MirrorReceiver"
Cohesion: 0.10
Nodes (5): decode_frame_payload(), MirrorReceiver, MirrorStats, read_packet_from_socket(), recv_exact()

### Community 7 - "USB Communication Engine (`usbmuxd` + `pymobiledevice3`)"
Cohesion: 0.25
Nodes (6): Kiểm tra thủ công Phase 1, Nguyên lý hoạt động, USB Communication Engine (`usbmuxd` + `pymobiledevice3`), Chạy kiểm tra Phase 1 (USB Device Detection), Trạng thái hiện tại, Windows VCam Studio + iPhone Remote Control System

### Community 8 - "xtool.yml"
Cohesion: 0.25
Nodes (7): bundleID, extensions, infoPath, product, infoPath, product, version

### Community 9 - "Hướng dẫn Build & Cài đặt (Windows + iPhone `VCamReceiver`)"
Cohesion: 0.40
Nodes (4): 1. Windows VCam Studio (Python 3.10+), 2. iPhone `VCamReceiver` + `BroadcastExtension` (`xtool` trên Windows WSL 2), Hướng dẫn Build & Cài đặt (Windows + iPhone `VCamReceiver`), Quy trình build bằng `xtool` (trong WSL 2 Ubuntu)

### Community 10 - "test_device_detector.py"
Cohesion: 0.09
Nodes (4): TestUsbDeviceDetector, TestUsbTransport, TestMirrorReceiver, TestProtocol

### Community 11 - "base"
Cohesion: 0.07
Nodes (32): APPLICATION_EXTENSION_API_ONLY, GENERATE_INFOPLIST_FILE, IPHONEOS_DEPLOYMENT_TARGET, ONLY_ACTIVE_ARCH, PRODUCT_BUNDLE_IDENTIFIER, SWIFT_VERSION, TARGETED_DEVICE_FAMILY, info (+24 more)

### Community 15 - "steps"
Cohesion: 0.11
Nodes (17): runs-on, steps, jobs, build-ipa, name, on, push, workflow_dispatch (+9 more)

## Knowledge Gaps
- **4 isolated node(s):** `CoreImage`, `Foundation`, `Network`, `PackageDescription`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 158 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `run_async()` connect `phase1_detect.py` to `UsbTransport`?**
  _High betweenness centrality (0.132) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `UsbDeviceDetector` (e.g. with `IOSDeviceInfo` and `PairingStatus`) actually correct?**
  _`UsbDeviceDetector` has 2 INFERRED edges - model-reasoned connections that need verification._
- **What connects `CoreImage`, `Foundation`, `Network` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `phase1_detect.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0945945945945946 - nodes in this community are weakly interconnected._
- **Why does `SampleHandler` connect `SampleHandler` to `ReceiverViewController`?**
  _High betweenness centrality (0.105) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `UsbTransport` (e.g. with `TransportState` and `TransportStatus`) actually correct?**
  _`UsbTransport` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `ReceiverViewController` be split into smaller, more focused modules?**
  _Cohesion score 0.11428571428571428 - nodes in this community are weakly interconnected._