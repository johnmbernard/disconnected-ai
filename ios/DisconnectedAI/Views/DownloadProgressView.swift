import SwiftUI

struct DownloadProgressView: View {
    @EnvironmentObject private var solutionStore: SolutionStore
    @EnvironmentObject private var libraryModel: LibraryViewModel
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            ZStack {
                AtmosphereBackground()
                VStack(alignment: .leading, spacing: 20) {
                    Text(title)
                        .font(DAITheme.brandFontCompact)
                        .foregroundStyle(DAITheme.ink)

                    Text(solutionStore.installProgress.detail.isEmpty
                         ? "Working…"
                         : solutionStore.installProgress.detail)
                        .font(DAITheme.bodyFont)
                        .foregroundStyle(DAITheme.muted)
                        .fixedSize(horizontal: false, vertical: true)

                    ProgressView(value: solutionStore.installProgress.fraction)
                        .tint(DAITheme.signal)
                        .animation(.easeInOut(duration: 0.2), value: solutionStore.installProgress.fraction)

                    phaseList

                    if let error = solutionStore.installProgress.errorMessage {
                        Text(error)
                            .font(DAITheme.captionFont)
                            .foregroundStyle(DAITheme.danger)
                    }

                    Spacer()

                    if !solutionStore.installProgress.isActive {
                        Button("Done") {
                            libraryModel.showInstallSheet = false
                            libraryModel.pendingReplace = nil
                            dismiss()
                        }
                        .buttonStyle(PrimaryButtonStyle())
                    }
                }
                .padding(20)
            }
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .principal) {
                    Text("Install")
                        .font(DAITheme.captionFont)
                        .foregroundStyle(DAITheme.ink)
                }
            }
            .interactiveDismissDisabled(solutionStore.installProgress.isActive)
        }
        .preferredColorScheme(.dark)
    }

    private var title: String {
        switch solutionStore.installProgress.phase {
        case .idle: return "Starting…"
        case .downloading: return "Downloading"
        case .verifying: return "Verifying"
        case .activating: return "Activating"
        case .cleaningUp: return "Replacing prior"
        case .completed: return "Installed"
        case .failed: return "Install failed"
        }
    }

    private var phaseList: some View {
        VStack(alignment: .leading, spacing: 8) {
            PhaseRow(label: "Download to staging", done: past(.downloading))
            PhaseRow(label: "Verify manifest + checksums", done: past(.verifying))
            PhaseRow(label: "Activate (atomic swap)", done: past(.activating))
            PhaseRow(label: "Delete previous solution", done: past(.cleaningUp) || solutionStore.installProgress.phase == .completed)
        }
        .padding(.top, 4)
    }

    private func past(_ phase: InstallPhase) -> Bool {
        let order: [InstallPhase] = [
            .downloading, .verifying, .activating, .cleaningUp, .completed
        ]
        guard let current = order.firstIndex(of: solutionStore.installProgress.phase),
              let target = order.firstIndex(of: phase)
        else {
            return solutionStore.installProgress.phase == .completed
        }
        return current > target || solutionStore.installProgress.phase == .completed
    }
}

struct PhaseRow: View {
    let label: String
    let done: Bool

    var body: some View {
        HStack(spacing: 10) {
            Image(systemName: done ? "checkmark.circle.fill" : "circle")
                .foregroundStyle(done ? DAITheme.ok : DAITheme.muted)
            Text(label)
                .font(DAITheme.captionFont)
                .foregroundStyle(done ? DAITheme.ink : DAITheme.muted)
        }
    }
}

struct PrimaryButtonStyle: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(.custom("Syne", size: 16).weight(.bold))
            .foregroundStyle(Color(red: 0.08, green: 0.07, blue: 0.05))
            .frame(maxWidth: .infinity)
            .padding(.vertical, 14)
            .background(
                RoundedRectangle(cornerRadius: 16, style: .continuous)
                    .fill(
                        LinearGradient(
                            colors: [DAITheme.signal, Color(red: 0.72, green: 0.54, blue: 0.27)],
                            startPoint: .topLeading,
                            endPoint: .bottomTrailing
                        )
                    )
                    .opacity(configuration.isPressed ? 0.85 : 1)
            )
    }
}
