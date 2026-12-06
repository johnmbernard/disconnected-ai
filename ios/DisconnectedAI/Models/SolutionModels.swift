import Foundation

/// Registry listing entry (online catalog). Mirrors future GCP/index.json shapes.
struct SolutionListing: Identifiable, Codable, Equatable, Hashable {
    var id: String { "\(slug)-\(version)" }

    let name: String
    let slug: String
    let version: String
    let description: String
    let sizeBytes: Int64
    let sourceType: String
    let modelStatus: String
    /// Local fixture name under Resources/Fixtures, or remote URL later.
    let fixtureName: String?
    let downloadURL: URL?

    var displaySize: String {
        ByteCountFormatter.string(fromByteCount: sizeBytes, countStyle: .file)
    }
}

enum ReplacePolicy: String, Codable, Equatable {
    case deviceSingleton = "device_singleton"
}

enum ModelPackageStatus: String, Codable, Equatable {
    case placeholder
    case ready
}

struct FileChecksum: Codable, Equatable {
    let sha256: String
}

struct KBPackageInfo: Codable, Equatable {
    let path: String
    let files: [String]?
}

struct ModelPackageInfo: Codable, Equatable {
    let path: String
    let status: ModelPackageStatus
    let descriptor: String
    let weights: String
}

struct PackageSourceInfo: Codable, Equatable {
    let type: String?
    let label: String?
}

/// Root `manifest.json` from a `.dasol` / solution package (format v1).
struct SolutionManifest: Codable, Equatable {
    let formatVersion: Int
    let name: String
    let slug: String
    let version: String
    let replacePolicy: ReplacePolicy
    let createdAt: String
    let minAppVersion: String?
    let description: String?
    let source: PackageSourceInfo?
    let kb: KBPackageInfo
    let model: ModelPackageInfo
    let files: [String: FileChecksum]

    enum CodingKeys: String, CodingKey {
        case formatVersion = "format_version"
        case name
        case slug
        case version
        case replacePolicy = "replace_policy"
        case createdAt = "created_at"
        case minAppVersion = "min_app_version"
        case description
        case source
        case kb
        case model
        case files
    }

    var solutionFolderName: String { "\(slug)-\(version)" }
}

struct ActiveSolutionPointer: Codable, Equatable {
    let slug: String
    let version: String
    let installedAt: Date
    let folderName: String

    var displayLabel: String { "\(slug) \(version)" }
}

enum InstallPhase: String, Equatable {
    case idle
    case downloading
    case verifying
    case activating
    case cleaningUp
    case completed
    case failed
}

struct InstallProgress: Equatable {
    var phase: InstallPhase = .idle
    var fraction: Double = 0
    var detail: String = ""
    var errorMessage: String?

    var isActive: Bool {
        switch phase {
        case .downloading, .verifying, .activating, .cleaningUp:
            return true
        default:
            return false
        }
    }
}
