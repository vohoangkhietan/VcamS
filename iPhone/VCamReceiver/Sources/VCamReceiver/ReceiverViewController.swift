import ReplayKit
import UIKit

final class ReceiverViewController: UIViewController {
    private let statusLabel = UILabel()
    private let ipField = UITextField()
    private let portField = UITextField()
    private let saveButton = UIButton(type: .system)
    private let broadcastPicker = RPSystemBroadcastPickerView(
        frame: CGRect(x: 0, y: 0, width: 64, height: 64)
    )
    private let previewImageView = UIImageView()

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = UIColor(red: 0.07, green: 0.08, blue: 0.11, alpha: 1.0)
        setupUI()
        loadSavedTarget()
    }

    private func setupUI() {
        let titleLabel = UILabel()
        titleLabel.text = "VCam Receiver & Mirror"
        titleLabel.font = .boldSystemFont(ofSize: 22)
        titleLabel.textColor = .white
        titleLabel.textAlignment = .center

        statusLabel.text = "USB Mirror Port: 9500 (Sẵn sàng cho usbmuxd)"
        statusLabel.font = .systemFont(ofSize: 13)
        statusLabel.textColor = UIColor.systemGreen
        statusLabel.numberOfLines = 0
        statusLabel.textAlignment = .center

        ipField.placeholder = "Windows LAN IP (tùy chọn cho Wi-Fi)"
        ipField.borderStyle = .roundedRect
        ipField.backgroundColor = UIColor(white: 0.16, alpha: 1.0)
        ipField.textColor = .white
        ipField.keyboardType = .numbersAndPunctuation

        portField.placeholder = "Port (mặc định 9500)"
        portField.borderStyle = .roundedRect
        portField.backgroundColor = UIColor(white: 0.16, alpha: 1.0)
        portField.textColor = .white
        portField.keyboardType = .numberPad

        saveButton.setTitle("Lưu cấu hình Wi-Fi", for: .normal)
        saveButton.backgroundColor = UIColor.systemBlue
        saveButton.setTitleColor(.white, for: .normal)
        saveButton.layer.cornerRadius = 8
        saveButton.heightAnchor.constraint(equalToConstant: 44).isActive = true
        saveButton.addTarget(self, action: #selector(saveTargetTapped), for: .touchUpInside)

        broadcastPicker.preferredExtension = "com.vcams.receiver.BroadcastExtension"
        broadcastPicker.showsMicrophoneButton = false

        let pickerHint = UILabel()
        pickerHint.text = "Chạm biểu tượng Broadcast bên dưới để bắt đầu Mirror màn hình:"
        pickerHint.font = .systemFont(ofSize: 13)
        pickerHint.textColor = .lightGray
        pickerHint.textAlignment = .center
        pickerHint.numberOfLines = 0

        previewImageView.backgroundColor = UIColor(white: 0.12, alpha: 1.0)
        previewImageView.contentMode = .scaleAspectFit
        previewImageView.layer.cornerRadius = 8
        previewImageView.clipsToBounds = true

        let stack = UIStackView(arrangedSubviews: [
            titleLabel,
            statusLabel,
            ipField,
            portField,
            saveButton,
            pickerHint,
            broadcastPicker,
            previewImageView,
        ])
        stack.axis = .vertical
        stack.spacing = 12
        stack.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(stack)

        NSLayoutConstraint.activate([
            stack.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor, constant: 16),
            stack.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 20),
            stack.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -20),
            stack.bottomAnchor.constraint(equalTo: view.safeAreaLayoutGuide.bottomAnchor, constant: -16),
            broadcastPicker.heightAnchor.constraint(equalToConstant: 64),
        ])
    }

    private func loadSavedTarget() {
        let defaults = UserDefaults.standard
        ipField.text = defaults.string(forKey: "vcams_wifi_host") ?? ""
        let port = defaults.integer(forKey: "vcams_port")
        portField.text = port > 0 ? "\(port)" : "9500"
    }

    @objc private func saveTargetTapped() {
        let defaults = UserDefaults.standard
        defaults.set(ipField.text?.trimmingCharacters(in: .whitespacesAndNewlines), forKey: "vcams_wifi_host")
        let port = Int(portField.text ?? "") ?? 9500
        defaults.set(port, forKey: "vcams_port")
        statusLabel.text = "Đã lưu cấu hình (Port \(port)). Có thể bật Broadcast Mirroring."
    }
}
