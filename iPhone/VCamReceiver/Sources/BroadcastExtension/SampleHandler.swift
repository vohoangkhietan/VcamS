import CoreImage
import Foundation
import Network
import ReplayKit
import UIKit

final class SampleHandler: RPBroadcastSampleHandler {
    private let networkQueue = DispatchQueue(label: "com.vcams.broadcast.net")
    private let ciContext = CIContext(options: [.useSoftwareRenderer: false])

    private var listener: NWListener?
    private var activeConnection: NWConnection?
    private var isSending = false
    private var messageCounter: UInt64 = 0
    private var lastFrameTime: CFAbsoluteTime = 0

    // iPhone 7 memory limit for Broadcast Extension is ~50MB; cap at ~18 FPS & 720p scale.
    private let minFrameInterval: CFAbsoluteTime = 1.0 / 18.0
    private let maxDimension: CGFloat = 720.0

    override func broadcastStarted(withSetupInfo setupInfo: [String: NSObject]?) {
        startUSBListener(port: 9500)
    }

    override func broadcastPaused() {}

    override func broadcastResumed() {}

    override func broadcastFinished() {
        networkQueue.async { [weak self] in
            self?.activeConnection?.cancel()
            self?.activeConnection = nil
            self?.listener?.cancel()
            self?.listener = nil
        }
    }

    override func processSampleBuffer(
        _ sampleBuffer: CMSampleBuffer,
        with sampleBufferType: RPSampleBufferType
    ) {
        guard sampleBufferType == .video else { return }

        let now = CFAbsoluteTimeGetCurrent()
        if now - lastFrameTime < minFrameInterval {
            return
        }

        var canSend = false
        networkQueue.sync {
            if activeConnection != nil && !isSending {
                canSend = true
                isSending = true
            }
        }
        guard canSend else { return }
        lastFrameTime = now

        guard let pixelBuffer = CMSampleBufferGetImageBuffer(sampleBuffer),
              let jpegData = encodeJPEG(pixelBuffer: pixelBuffer, quality: 0.65)
        else {
            networkQueue.async { [weak self] in self?.isSending = false }
            return
        }

        messageCounter &+= 1
        let packet = buildPacket(msgType: 0x10, messageId: messageCounter, payload: jpegData)

        networkQueue.async { [weak self] in
            guard let self = self, let conn = self.activeConnection else {
                self?.isSending = false
                return
            }
            conn.send(content: packet, completion: .contentProcessed { [weak self] _ in
                self?.isSending = false
            })
        }
    }

    private func startUSBListener(port: UInt16) {
        guard let nwPort = NWEndpoint.Port(rawValue: port) else { return }
        do {
            let params = NWParameters.tcp
            params.allowLocalEndpointReuse = true
            let listener = try NWListener(using: params, on: nwPort)
            listener.newConnectionHandler = { [weak self] conn in
                guard let self = self else { return }
                self.activeConnection?.cancel()
                self.activeConnection = conn
                conn.start(queue: self.networkQueue)
            }
            listener.start(queue: networkQueue)
            self.listener = listener
        } catch {
            // Extension cannot present UI directly; fail silently and wait for restart.
        }
    }

    private func encodeJPEG(pixelBuffer: CVPixelBuffer, quality: CGFloat) -> Data? {
        var ciImage = CIImage(cvPixelBuffer: pixelBuffer)
        let extent = ciImage.extent
        let maxSide = max(extent.width, extent.height)
        if maxSide > maxDimension && maxSide > 0 {
            let scale = maxDimension / maxSide
            ciImage = ciImage.transformed(by: CGAffineTransform(scaleX: scale, y: scale))
        }
        guard let cgImage = ciContext.createCGImage(ciImage, from: ciImage.extent) else {
            return nil
        }
        return UIImage(cgImage: cgImage).jpegData(compressionQuality: quality)
    }

    private func buildPacket(msgType: UInt8, messageId: UInt64, payload: Data) -> Data {
        var data = Data(capacity: 32 + payload.count)
        data.append(contentsOf: [0x56, 0x43]) // "VC"
        data.append(1) // protocol version
        data.append(msgType)
        appendBigEndian(UInt64(payload.count), to: &data)
        appendBigEndian(messageId, to: &data)
        appendBigEndian(UInt32(0), to: &data) // session_id
        appendBigEndian(Date().timeIntervalSince1970.bitPattern, to: &data)
        appendBigEndian(UInt32(0), to: &data) // reserved
        data.append(payload)
        return data
    }

    private func appendBigEndian<T: FixedWidthInteger>(_ value: T, to data: inout Data) {
        var big = value.bigEndian
        withUnsafeBytes(of: &big) { data.append(contentsOf: $0) }
    }
}
