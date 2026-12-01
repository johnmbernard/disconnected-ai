import Combine
import Foundation

@MainActor
final class AppSettings: ObservableObject {
    @Published var nodeBaseURL: String {
        didSet { UserDefaults.standard.set(nodeBaseURL, forKey: Keys.nodeBaseURL) }
    }

    @Published var topK: Int {
        didSet { UserDefaults.standard.set(topK, forKey: Keys.topK) }
    }

    private enum Keys {
        static let nodeBaseURL = "dai.nodeBaseURL"
        static let topK = "dai.topK"
    }

    init() {
        self.nodeBaseURL = UserDefaults.standard.string(forKey: Keys.nodeBaseURL)
            ?? "http://127.0.0.1:7860"
        let storedTopK = UserDefaults.standard.object(forKey: Keys.topK) as? Int
        self.topK = storedTopK ?? 5
    }

    var normalizedBaseURL: URL? {
        let trimmed = nodeBaseURL.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { return nil }
        if trimmed.hasSuffix("/") {
            return URL(string: String(trimmed.dropLast()))
        }
        return URL(string: trimmed)
    }
}
