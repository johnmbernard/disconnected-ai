import Combine
import Foundation

@MainActor
final class AppSettings: ObservableObject {
    /// When true, catalog uses the bundled mock registry (no GCP).
    @Published var useMockRegistry: Bool {
        didSet { UserDefaults.standard.set(useMockRegistry, forKey: Keys.useMockRegistry) }
    }

    /// Reserved for a future registry base URL after GCP auth.
    @Published var registryBaseURL: String {
        didSet { UserDefaults.standard.set(registryBaseURL, forKey: Keys.registryBaseURL) }
    }

    private enum Keys {
        static let useMockRegistry = "dai.useMockRegistry"
        static let registryBaseURL = "dai.registryBaseURL"
    }

    init() {
        if UserDefaults.standard.object(forKey: Keys.useMockRegistry) == nil {
            self.useMockRegistry = true
        } else {
            self.useMockRegistry = UserDefaults.standard.bool(forKey: Keys.useMockRegistry)
        }
        self.registryBaseURL = UserDefaults.standard.string(forKey: Keys.registryBaseURL) ?? ""
    }

    var appVersionLabel: String {
        let short = Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "0.1.0"
        let build = Bundle.main.infoDictionary?["CFBundleVersion"] as? String ?? "1"
        return "\(short) (\(build))"
    }
}
