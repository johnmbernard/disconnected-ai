import Combine
import Foundation

/// On-device layout (from package format docs):
/// Application Support/DisconnectedAI/
///   active.json
///   solutions/<slug>-<version>/
///   staging/<download-id>/
@MainActor
final class SolutionStore: ObservableObject {
    @Published private(set) var active: ActiveSolutionPointer?
    @Published private(set) var activeManifest: SolutionManifest?
    @Published private(set) var installProgress = InstallProgress()
    @Published var lastError: String?

    private let fileManager: FileManager
    private let rootURL: URL
    private let decoder = JSONDecoder()

    init(fileManager: FileManager = .default) {
        self.fileManager = fileManager
        let support = fileManager.urls(for: .applicationSupportDirectory, in: .userDomainMask).first
            ?? fileManager.temporaryDirectory
        self.rootURL = support.appendingPathComponent("DisconnectedAI", isDirectory: true)
        try? fileManager.createDirectory(
            at: rootURL.appendingPathComponent("solutions", isDirectory: true),
            withIntermediateDirectories: true
        )
        try? fileManager.createDirectory(
            at: rootURL.appendingPathComponent("staging", isDirectory: true),
            withIntermediateDirectories: true
        )
        reloadActive()
    }

    var solutionsURL: URL { rootURL.appendingPathComponent("solutions", isDirectory: true) }
    var stagingURL: URL { rootURL.appendingPathComponent("staging", isDirectory: true) }
    var activePointerURL: URL { rootURL.appendingPathComponent("active.json") }

    var activeSolutionURL: URL? {
        guard let active else { return nil }
        return solutionsURL.appendingPathComponent(active.folderName, isDirectory: true)
    }

    var hasActiveSolution: Bool { active != nil }

    func reloadActive() {
        guard fileManager.fileExists(atPath: activePointerURL.path) else {
            active = nil
            activeManifest = nil
            return
        }
        do {
            let data = try Data(contentsOf: activePointerURL)
            let pointerDecoder = JSONDecoder()
            pointerDecoder.dateDecodingStrategy = .iso8601
            let pointer = try pointerDecoder.decode(ActiveSolutionPointer.self, from: data)
            let manifestURL = solutionsURL
                .appendingPathComponent(pointer.folderName, isDirectory: true)
                .appendingPathComponent("manifest.json")
            guard fileManager.fileExists(atPath: manifestURL.path) else {
                active = nil
                activeManifest = nil
                return
            }
            let manifest = try decoder.decode(SolutionManifest.self, from: Data(contentsOf: manifestURL))
            active = pointer
            activeManifest = manifest
            lastError = nil
        } catch {
            active = nil
            activeManifest = nil
            lastError = error.localizedDescription
        }
    }

    func updateProgress(_ progress: InstallProgress) {
        installProgress = progress
    }

    func setActive(manifest: SolutionManifest, folderName: String) throws {
        let pointer = ActiveSolutionPointer(
            slug: manifest.slug,
            version: manifest.version,
            installedAt: Date(),
            folderName: folderName
        )
        let pointerEncoder = JSONEncoder()
        pointerEncoder.dateEncodingStrategy = .iso8601
        pointerEncoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        let data = try pointerEncoder.encode(pointer)
        try data.write(to: activePointerURL, options: .atomic)
        active = pointer
        activeManifest = manifest
    }

    /// Remove active pointer and delete all installed solution folders (dev / settings).
    func wipeAllSolutions() throws {
        if fileManager.fileExists(atPath: activePointerURL.path) {
            try fileManager.removeItem(at: activePointerURL)
        }
        if fileManager.fileExists(atPath: solutionsURL.path) {
            try fileManager.removeItem(at: solutionsURL)
        }
        try fileManager.createDirectory(at: solutionsURL, withIntermediateDirectories: true)
        clearStaging()
        active = nil
        activeManifest = nil
    }

    func clearStaging() {
        guard let contents = try? fileManager.contentsOfDirectory(
            at: stagingURL,
            includingPropertiesForKeys: nil
        ) else { return }
        for url in contents {
            try? fileManager.removeItem(at: url)
        }
    }

    func makeStagingDirectory() throws -> URL {
        let id = UUID().uuidString.lowercased()
        let url = stagingURL.appendingPathComponent(id, isDirectory: true)
        try fileManager.createDirectory(at: url, withIntermediateDirectories: true)
        return url
    }
}
