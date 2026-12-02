import Combine
import Foundation

@MainActor
final class LibraryViewModel: ObservableObject {
    @Published var listings: [SolutionListing] = []
    @Published var isLoading = false
    @Published var errorMessage: String?
    @Published var pendingReplace: SolutionListing?
    @Published var showReplaceConfirm = false
    @Published var showInstallSheet = false

    private var registry: SolutionRegistry = MockSolutionRegistry()
    private var installer: DownloadInstaller?
    private weak var store: SolutionStore?
    private weak var settings: AppSettings?

    func bind(store: SolutionStore, settings: AppSettings) {
        self.store = store
        self.settings = settings
        self.installer = DownloadInstaller(store: store)
        self.registry = MockSolutionRegistry()
    }

    func refresh() async {
        isLoading = true
        errorMessage = nil
        defer { isLoading = false }

        guard settings?.useMockRegistry != false else {
            errorMessage = SolutionRegistryError.remoteUnavailable.localizedDescription
            listings = []
            return
        }

        do {
            listings = try await registry.listSolutions()
            if listings.isEmpty {
                errorMessage = SolutionRegistryError.empty.localizedDescription
            }
        } catch {
            errorMessage = error.localizedDescription
            listings = []
        }
    }

    func requestInstall(_ listing: SolutionListing) {
        if store?.hasActiveSolution == true {
            pendingReplace = listing
            showReplaceConfirm = true
        } else {
            pendingReplace = listing
            showInstallSheet = true
            Task { await performInstall(listing, replacingConfirmed: true) }
        }
    }

    func confirmReplace() {
        guard let listing = pendingReplace else { return }
        showReplaceConfirm = false
        showInstallSheet = true
        Task { await performInstall(listing, replacingConfirmed: true) }
    }

    func cancelReplace() {
        pendingReplace = nil
        showReplaceConfirm = false
    }

    private func performInstall(_ listing: SolutionListing, replacingConfirmed: Bool) async {
        guard let installer else { return }
        do {
            try await installer.install(listing: listing, replacingConfirmed: replacingConfirmed)
        } catch {
            // Progress + lastError already recorded on the store.
        }
    }

    func isActive(_ listing: SolutionListing) -> Bool {
        guard let active = store?.active else { return false }
        return active.slug == listing.slug && active.version == listing.version
    }
}
