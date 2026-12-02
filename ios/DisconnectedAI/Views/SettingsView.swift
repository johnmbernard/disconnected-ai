import SwiftUI

struct SettingsView: View {
    @EnvironmentObject private var settings: AppSettings
    @EnvironmentObject private var solutionStore: SolutionStore
    @EnvironmentObject private var chatModel: ChatViewModel
    @State private var confirmWipe = false
    @State private var wipeError: String?

    var body: some View {
        NavigationStack {
            ZStack {
                AtmosphereBackground()
                Form {
                    Section {
                        LabeledContent("Version", value: settings.appVersionLabel)
                        LabeledContent("Bundle ID", value: Bundle.main.bundleIdentifier ?? "—")
                        Toggle("Use mock registry", isOn: $settings.useMockRegistry)
                    } header: {
                        Text("App")
                    } footer: {
                        Text("Mock registry ships bundled General Knowledge fixtures. Remote GCP registry lands after Cloud Store auth — no cloud models at query time.")
                    }

                    Section {
                        if let manifest = solutionStore.activeManifest {
                            LabeledContent("Name", value: manifest.name)
                            LabeledContent("Slug", value: manifest.slug)
                            LabeledContent("Version", value: manifest.version)
                            LabeledContent("Model", value: manifest.model.status.rawValue)
                            LabeledContent("Replace policy", value: manifest.replacePolicy.rawValue)
                        } else {
                            Text("None installed")
                                .foregroundStyle(DAITheme.muted)
                        }
                        Button("Remove installed solution", role: .destructive) {
                            confirmWipe = true
                        }
                        .disabled(!solutionStore.hasActiveSolution)
                    } header: {
                        Text("Active solution")
                    }

                    Section {
                        Text("1. Generate the Xcode project with XcodeGen.\n2. Open DisconnectedAI.xcodeproj in Xcode 15+.\n3. Select an iPhone simulator or a signed device team.\n4. Product → Archive for TestFlight / App Store Connect.")
                            .font(.footnote)
                            .foregroundStyle(DAITheme.muted)
                    } header: {
                        Text("TestFlight / App Store")
                    } footer: {
                        Text("Signing and Apple Developer account belong to Beastnard. Drop a 1024×1024 icon into AppIcon before store submission.")
                    }

                    if let wipeError {
                        Section {
                            Text(wipeError)
                                .foregroundStyle(DAITheme.danger)
                                .font(.footnote)
                        }
                    }
                }
                .scrollContentBackground(.hidden)
            }
            .navigationTitle("About")
            .navigationBarTitleDisplayMode(.inline)
            .alert("Remove solution?", isPresented: $confirmWipe) {
                Button("Cancel", role: .cancel) {}
                Button("Remove", role: .destructive) {
                    do {
                        try solutionStore.wipeAllSolutions()
                        chatModel.clearTranscript()
                        chatModel.refreshStatus()
                        wipeError = nil
                    } catch {
                        wipeError = error.localizedDescription
                    }
                }
            } message: {
                Text("Deletes the active package from Application Support. You can download again from Library while online.")
            }
        }
    }
}
