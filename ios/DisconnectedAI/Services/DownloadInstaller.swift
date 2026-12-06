import CryptoKit
import Foundation

enum InstallerError: LocalizedError {
    case fixtureMissing(String)
    case invalidManifest(String)
    case checksumMismatch(String)
    case missingFile(String)
    case activateFailed(String)
    case cancelled

    var errorDescription: String? {
        switch self {
        case let .fixtureMissing(name):
            return "Bundled package fixture “\(name)” is missing."
        case let .invalidManifest(detail):
            return "Package manifest invalid: \(detail)"
        case let .checksumMismatch(path):
            return "Checksum failed for \(path)."
        case let .missingFile(path):
            return "Required package file missing: \(path)."
        case let .activateFailed(detail):
            return "Activate failed: \(detail)"
        case .cancelled:
            return "Install cancelled."
        }
    }
}

/// Download → stage → verify → activate → delete prior (device_singleton).
/// v1: mock download copies a bundled fixture; remote `.dasol` comes after GCP.
@MainActor
final class DownloadInstaller {
    private let store: SolutionStore
    private let fileManager = FileManager.default

    init(store: SolutionStore) {
        self.store = store
    }

    func install(
        listing: SolutionListing,
        replacingConfirmed: Bool
    ) async throws {
        if store.hasActiveSolution && !replacingConfirmed {
            throw InstallerError.activateFailed("Confirm replace before installing over the active solution.")
        }

        store.lastError = nil
        store.updateProgress(InstallProgress(phase: .idle, fraction: 0, detail: "Starting…"))
        let stagingRoot = try store.makeStagingDirectory()

        do {
            try await downloadToStaging(listing: listing, stagingRoot: stagingRoot)
            let manifest = try await verifyStaging(stagingRoot: stagingRoot)
            try await activate(manifest: manifest, stagingRoot: stagingRoot)
            store.updateProgress(
                InstallProgress(phase: .completed, fraction: 1, detail: "Installed \(manifest.name) \(manifest.version)")
            )
        } catch {
            store.clearStaging()
            store.updateProgress(
                InstallProgress(
                    phase: .failed,
                    fraction: store.installProgress.fraction,
                    detail: "Install failed",
                    errorMessage: error.localizedDescription
                )
            )
            store.lastError = error.localizedDescription
            store.reloadActive()
            throw error
        }
    }

    // MARK: - Stages

    private func downloadToStaging(listing: SolutionListing, stagingRoot: URL) async throws {
        store.updateProgress(
            InstallProgress(phase: .downloading, fraction: 0.05, detail: "Preparing download…")
        )

        guard let fixture = listing.fixtureName else {
            throw InstallerError.fixtureMissing(listing.slug)
        }
        guard let fixtureURL = resolveFixtureURL(named: fixture) else {
            throw InstallerError.fixtureMissing(fixture)
        }
        try await copyFixture(from: fixtureURL, to: stagingRoot, listing: listing)
    }

    private func resolveFixtureURL(named fixture: String) -> URL? {
        let candidates: [URL] = [
            Bundle.main.bundleURL.appendingPathComponent("Fixtures/\(fixture)", isDirectory: true),
            Bundle.main.bundleURL.appendingPathComponent(fixture, isDirectory: true),
            Bundle.main.resourceURL?.appendingPathComponent("Fixtures/\(fixture)", isDirectory: true),
            Bundle.main.resourceURL?.appendingPathComponent(fixture, isDirectory: true)
        ].compactMap { $0 }

        for url in candidates where fileManager.fileExists(atPath: url.path) {
            return url
        }

        if let manifest = Bundle.main.url(
            forResource: "manifest",
            withExtension: "json",
            subdirectory: "Fixtures/\(fixture)"
        ) {
            return manifest.deletingLastPathComponent()
        }
        if let manifest = Bundle.main.url(
            forResource: "manifest",
            withExtension: "json",
            subdirectory: fixture
        ) {
            return manifest.deletingLastPathComponent()
        }
        return nil
    }

    private func copyFixture(from source: URL, to stagingRoot: URL, listing: SolutionListing) async throws {
        // Simulate progressive download UX (stub — no network).
        for step in 1...8 {
            try Task.checkCancellation()
            let fraction = Double(step) / 10.0
            store.updateProgress(
                InstallProgress(
                    phase: .downloading,
                    fraction: fraction,
                    detail: "Downloading \(listing.name)… \(Int(fraction * 100))%"
                )
            )
            try await Task.sleep(nanoseconds: 120_000_000)
        }

        try copyDirectory(from: source, to: stagingRoot)

        // Preview listing may advertise a different version than the fixture folder;
        // rewrite root manifest version fields when needed so replace/upgrade can be exercised.
        let manifestURL = stagingRoot.appendingPathComponent("manifest.json")
        var manifest = try loadManifest(at: manifestURL)
        if listing.version != manifest.version || listing.slug != manifest.slug {
            manifest = try rewriteIdentity(
                manifest: manifest,
                slug: listing.slug,
                version: listing.version,
                name: listing.name
            )
            let data = try JSONEncoder.sorted.encode(RewrittenManifest(from: manifest))
            try data.write(to: manifestURL, options: .atomic)
        }

        store.updateProgress(
            InstallProgress(phase: .downloading, fraction: 0.85, detail: "Download complete — staging package")
        )
    }

    private func verifyStaging(stagingRoot: URL) async throws -> SolutionManifest {
        store.updateProgress(
            InstallProgress(phase: .verifying, fraction: 0.88, detail: "Validating manifest…")
        )
        try await Task.sleep(nanoseconds: 80_000_000)

        let manifestURL = stagingRoot.appendingPathComponent("manifest.json")
        guard fileManager.fileExists(atPath: manifestURL.path) else {
            throw InstallerError.missingFile("manifest.json")
        }

        let manifest = try loadManifest(at: manifestURL)
        guard manifest.formatVersion == 1 else {
            throw InstallerError.invalidManifest("unsupported format_version \(manifest.formatVersion)")
        }
        guard manifest.replacePolicy == .deviceSingleton else {
            throw InstallerError.invalidManifest("unsupported replace_policy")
        }

        store.updateProgress(
            InstallProgress(phase: .verifying, fraction: 0.92, detail: "Verifying checksums…")
        )

        for (relativePath, checksum) in manifest.files {
            let fileURL = stagingRoot.appendingPathComponent(relativePath)
            guard fileManager.fileExists(atPath: fileURL.path) else {
                throw InstallerError.missingFile(relativePath)
            }
            let digest = try sha256Hex(of: fileURL)
            // Preview rewrite changes only root manifest.json (not listed in files map).
            // Fixture file digests must still match.
            if digest != checksum.sha256.lowercased() {
                throw InstallerError.checksumMismatch(relativePath)
            }
        }

        let requiredKB = ["chunks.json", "manifest.json"]
        for name in requiredKB {
            let path = stagingRoot.appendingPathComponent("kb/\(name)")
            guard fileManager.fileExists(atPath: path.path) else {
                throw InstallerError.missingFile("kb/\(name)")
            }
        }

        let modelDescriptor = stagingRoot.appendingPathComponent(manifest.model.descriptor)
        let modelWeights = stagingRoot.appendingPathComponent(manifest.model.weights)
        guard fileManager.fileExists(atPath: modelDescriptor.path) else {
            throw InstallerError.missingFile(manifest.model.descriptor)
        }
        guard fileManager.fileExists(atPath: modelWeights.path) else {
            throw InstallerError.missingFile(manifest.model.weights)
        }

        store.updateProgress(
            InstallProgress(phase: .verifying, fraction: 0.95, detail: "Package verified")
        )
        return manifest
    }

    private func activate(manifest: SolutionManifest, stagingRoot: URL) async throws {
        store.updateProgress(
            InstallProgress(phase: .activating, fraction: 0.97, detail: "Activating solution…")
        )
        try await Task.sleep(nanoseconds: 80_000_000)

        let folderName = manifest.solutionFolderName
        let destination = store.solutionsURL.appendingPathComponent(folderName, isDirectory: true)
        let previous = store.active

        if fileManager.fileExists(atPath: destination.path) {
            try fileManager.removeItem(at: destination)
        }

        do {
            try fileManager.moveItem(at: stagingRoot, to: destination)
        } catch {
            throw InstallerError.activateFailed(error.localizedDescription)
        }

        try store.setActive(manifest: manifest, folderName: folderName)

        store.updateProgress(
            InstallProgress(phase: .cleaningUp, fraction: 0.99, detail: "Removing previous solution…")
        )

        if let previous,
           previous.folderName != folderName {
            let oldURL = store.solutionsURL.appendingPathComponent(previous.folderName, isDirectory: true)
            if fileManager.fileExists(atPath: oldURL.path) {
                try? fileManager.removeItem(at: oldURL)
            }
        }

        store.clearStaging()
        store.reloadActive()
    }

    // MARK: - Helpers

    private func loadManifest(at url: URL) throws -> SolutionManifest {
        do {
            return try JSONDecoder().decode(SolutionManifest.self, from: Data(contentsOf: url))
        } catch {
            throw InstallerError.invalidManifest(error.localizedDescription)
        }
    }

    private func copyDirectory(from source: URL, to destination: URL) throws {
        if fileManager.fileExists(atPath: destination.path) {
            try fileManager.removeItem(at: destination)
        }
        try fileManager.createDirectory(at: destination, withIntermediateDirectories: true)
        guard let enumerator = fileManager.enumerator(
            at: source,
            includingPropertiesForKeys: [.isDirectoryKey],
            options: [.skipsHiddenFiles]
        ) else {
            throw InstallerError.fixtureMissing(source.lastPathComponent)
        }

        for case let fileURL as URL in enumerator {
            let relative = fileURL.path.replacingOccurrences(of: source.path + "/", with: "")
            let target = destination.appendingPathComponent(relative)
            var isDir: ObjCBool = false
            fileManager.fileExists(atPath: fileURL.path, isDirectory: &isDir)
            if isDir.boolValue {
                try fileManager.createDirectory(at: target, withIntermediateDirectories: true)
            } else {
                try fileManager.createDirectory(
                    at: target.deletingLastPathComponent(),
                    withIntermediateDirectories: true
                )
                try fileManager.copyItem(at: fileURL, to: target)
            }
        }
    }

    private func sha256Hex(of url: URL) throws -> String {
        let data = try Data(contentsOf: url)
        let digest = SHA256.hash(data: data)
        return digest.map { String(format: "%02x", $0) }.joined()
    }

    private func rewriteIdentity(
        manifest: SolutionManifest,
        slug: String,
        version: String,
        name: String
    ) throws -> SolutionManifest {
        SolutionManifest(
            formatVersion: manifest.formatVersion,
            name: name,
            slug: slug,
            version: version,
            replacePolicy: manifest.replacePolicy,
            createdAt: ISO8601DateFormatter().string(from: Date()),
            minAppVersion: manifest.minAppVersion,
            description: manifest.description,
            source: manifest.source,
            kb: manifest.kb,
            model: manifest.model,
            files: manifest.files
        )
    }
}

private extension JSONEncoder {
    static var sorted: JSONEncoder {
        let e = JSONEncoder()
        e.outputFormatting = [.prettyPrinted, .sortedKeys]
        return e
    }
}

/// Encode SolutionManifest with snake_case keys matching the on-disk contract.
private struct RewrittenManifest: Encodable {
    let format_version: Int
    let name: String
    let slug: String
    let version: String
    let replace_policy: String
    let created_at: String
    let min_app_version: String?
    let description: String?
    let source: PackageSourceInfo?
    let kb: KBPackageInfo
    let model: ModelEncodable
    let files: [String: FileChecksum]

    struct ModelEncodable: Encodable {
        let path: String
        let status: String
        let descriptor: String
        let weights: String
    }

    init(from manifest: SolutionManifest) {
        format_version = manifest.formatVersion
        name = manifest.name
        slug = manifest.slug
        version = manifest.version
        replace_policy = manifest.replacePolicy.rawValue
        created_at = manifest.createdAt
        min_app_version = manifest.minAppVersion
        description = manifest.description
        source = manifest.source
        kb = manifest.kb
        model = ModelEncodable(
            path: manifest.model.path,
            status: manifest.model.status.rawValue,
            descriptor: manifest.model.descriptor,
            weights: manifest.model.weights
        )
        files = manifest.files
    }
}
