import Foundation

protocol SolutionRegistry: Sendable {
    func listSolutions() async throws -> [SolutionListing]
}

/// Online catalog stub. No GCP — returns fixtures that map to bundled packages.
struct MockSolutionRegistry: SolutionRegistry {
    func listSolutions() async throws -> [SolutionListing] {
        try await Task.sleep(nanoseconds: 350_000_000)
        return Self.catalog
    }

    static let catalog: [SolutionListing] = [
        SolutionListing(
            name: "General Knowledge",
            slug: "general-knowledge",
            version: "0.1.0",
            description: "ZIM-shaped KB stubs plus an on-device model placeholder. First Synapse package for App Store / TestFlight path.",
            sizeBytes: 48_000,
            sourceType: "zim",
            modelStatus: "placeholder",
            fixtureName: "general-knowledge-0.1.0",
            downloadURL: nil
        ),
        SolutionListing(
            name: "General Knowledge (preview)",
            slug: "general-knowledge",
            version: "0.1.1-preview",
            description: "Same fixture content under a newer version to exercise replace/upgrade scaffolding.",
            sizeBytes: 48_000,
            sourceType: "zim",
            modelStatus: "placeholder",
            fixtureName: "general-knowledge-0.1.0",
            downloadURL: nil
        )
    ]
}

enum SolutionRegistryError: LocalizedError {
    case empty
    case remoteUnavailable

    var errorDescription: String? {
        switch self {
        case .empty:
            return "No solutions are published yet."
        case .remoteUnavailable:
            return "Registry is unavailable. Use the mock catalog until GCP Cloud Store is provisioned."
        }
    }
}
