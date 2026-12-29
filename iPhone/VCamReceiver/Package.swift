// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "VCamReceiver",
    platforms: [
        .iOS(.v15)
    ],
    products: [
        .library(name: "VCamReceiver", targets: ["VCamReceiver"]),
        .library(name: "BroadcastExtension", targets: ["BroadcastExtension"]),
    ],
    targets: [
        .target(
            name: "VCamReceiver",
            path: "Sources/VCamReceiver"
        ),
        .target(
            name: "BroadcastExtension",
            path: "Sources/BroadcastExtension"
        ),
    ]
)
