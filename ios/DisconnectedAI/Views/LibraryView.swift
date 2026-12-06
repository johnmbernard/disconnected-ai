import SwiftUI

struct LibraryView: View {
    @EnvironmentObject private var libraryModel: LibraryViewModel
    @EnvironmentObject private var solutionStore: SolutionStore

    var body: some View {
        NavigationStack {
            ZStack {
                AtmosphereBackground()
                ScrollView {
                    VStack(alignment: .leading, spacing: 18) {
                        header
                        activeBanner
                        catalogSection
                    }
                    .padding(.horizontal, 16)
                    .padding(.vertical, 12)
                }
            }
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .principal) {
                    Text("Disconnected AI")
                        .font(DAITheme.brandFontCompact)
                        .foregroundStyle(DAITheme.ink)
                }
                ToolbarItem(placement: .topBarTrailing) {
                    Button {
                        Task { await libraryModel.refresh() }
                    } label: {
                        Image(systemName: "arrow.clockwise")
                            .foregroundStyle(DAITheme.signal)
                    }
                    .accessibilityLabel("Refresh catalog")
                }
            }
            .refreshable { await libraryModel.refresh() }
            .alert("Replace installed solution?", isPresented: $libraryModel.showReplaceConfirm) {
                Button("Cancel", role: .cancel) { libraryModel.cancelReplace() }
                Button("Replace", role: .destructive) { libraryModel.confirmReplace() }
            } message: {
                if let pending = libraryModel.pendingReplace, let active = solutionStore.activeManifest {
                    Text(
                        "\(pending.name) \(pending.version) will replace \(active.name) \(active.version). Only one solution can be active (device_singleton)."
                    )
                } else {
                    Text("Installing replaces any previous solution on this device.")
                }
            }
            .sheet(isPresented: $libraryModel.showInstallSheet) {
                DownloadProgressView()
                    .environmentObject(solutionStore)
                    .environmentObject(libraryModel)
                    .presentationDetents([.medium, .large])
            }
        }
    }

    private var header: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("Solutions")
                .font(DAITheme.brandFontCompact)
                .foregroundStyle(DAITheme.ink)
            Text("Download while online. Chat runs fully offline from the installed package — never a cloud model.")
                .font(DAITheme.bodyFont)
                .foregroundStyle(DAITheme.muted)
                .fixedSize(horizontal: false, vertical: true)
        }
        .padding(.top, 8)
    }

    @ViewBuilder
    private var activeBanner: some View {
        if let manifest = solutionStore.activeManifest {
            VStack(alignment: .leading, spacing: 6) {
                Text("Active on device")
                    .font(DAITheme.captionFont)
                    .foregroundStyle(DAITheme.signal)
                Text("\(manifest.name) · \(manifest.version)")
                    .font(DAITheme.bodyFont)
                    .foregroundStyle(DAITheme.ink)
                Text("Model: \(manifest.model.status.rawValue) · replace_policy: \(manifest.replacePolicy.rawValue)")
                    .font(DAITheme.captionFont)
                    .foregroundStyle(DAITheme.muted)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(14)
            .background(
                RoundedRectangle(cornerRadius: 16, style: .continuous)
                    .fill(DAITheme.surface.opacity(0.9))
                    .overlay(
                        RoundedRectangle(cornerRadius: 16, style: .continuous)
                            .stroke(DAITheme.signal.opacity(0.35), lineWidth: 1)
                    )
            )
        }
    }

    private var catalogSection: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                Text("Catalog")
                    .font(DAITheme.captionFont)
                    .foregroundStyle(DAITheme.muted)
                Spacer()
                Text("Mock registry")
                    .font(DAITheme.captionFont)
                    .foregroundStyle(DAITheme.signal.opacity(0.85))
            }

            if libraryModel.isLoading && libraryModel.listings.isEmpty {
                ProgressView("Loading catalog…")
                    .tint(DAITheme.signal)
                    .foreground(maxWidth: .infinity)
                    .padding(.vertical, 24)
            } else if let error = libraryModel.errorMessage, libraryModel.listings.isEmpty {
                Text(error)
                    .font(DAITheme.bodyFont)
                    .foregroundStyle(DAITheme.danger)
            } else {
                ForEach(libraryModel.listings) { listing in
                    SolutionRow(
                        listing: listing,
                        isActive: libraryModel.isActive(listing),
                        isBusy: solutionStore.installProgress.isActive
                    ) {
                        libraryModel.requestInstall(listing)
                    }
                }
            }
        }
    }
}

struct SolutionRow: View {
    let listing: SolutionListing
    let isActive: Bool
    let isBusy: Bool
    let onInstall: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(alignment: .firstTextBaseline) {
                Text(listing.name)
                    .font(DAITheme.bodyFont.weight(.semibold))
                    .foregroundStyle(DAITheme.ink)
                Spacer()
                Text(listing.version)
                    .font(DAITheme.captionFont)
                    .foregroundStyle(DAITheme.signal)
            }
            Text(listing.description)
                .font(DAITheme.captionFont)
                .foregroundStyle(DAITheme.muted)
                .fixedSize(horizontal: false, vertical: true)

            HStack(spacing: 12) {
                MetaChip(text: listing.sourceType.uppercased())
                MetaChip(text: listing.displaySize)
                MetaChip(text: "model \(listing.modelStatus)")
                Spacer(minLength: 0)
            }

            Button(action: onInstall) {
                Text(isActive ? "Reinstall" : "Download & install")
                    .font(.custom("Syne", size: 15).weight(.bold))
                    .foregroundStyle(Color(red: 0.08, green: 0.07, blue: 0.05))
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 12)
                    .background(
                        RoundedRectangle(cornerRadius: 14, style: .continuous)
                            .fill(
                                LinearGradient(
                                    colors: [DAITheme.signal, Color(red: 0.72, green: 0.54, blue: 0.27)],
                                    startPoint: .topLeading,
                                    endPoint: .bottomTrailing
                                )
                            )
                    )
            }
            .disabled(isBusy)
            .opacity(isBusy ? 0.55 : 1)
        }
        .padding(14)
        .background(
            RoundedRectangle(cornerRadius: 16, style: .continuous)
                .fill(DAITheme.surface.opacity(0.85))
                .overlay(
                    RoundedRectangle(cornerRadius: 16, style: .continuous)
                        .stroke(isActive ? DAITheme.ok.opacity(0.45) : DAITheme.line, lineWidth: 1)
                )
        )
    }
}

struct MetaChip: View {
    let text: String

    var body: some View {
        Text(text)
            .font(DAITheme.captionFont)
            .foregroundStyle(DAITheme.muted)
    }
}
