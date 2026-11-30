import SwiftUI

struct SettingsView: View {
    @EnvironmentObject private var settings: AppSettings
    @EnvironmentObject private var chatModel: ChatViewModel
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    TextField("http://192.168.1.20:7860", text: $settings.nodeBaseURL)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                        .keyboardType(.URL)
                    Stepper("Top-K retrieval: \(settings.topK)", value: $settings.topK, in: 1...10)
                } header: {
                    Text("Backpack node")
                } footer: {
                    Text("Run `python -m disconnected_ai app --host 0.0.0.0` on the portable node, then point this app at that LAN IP.")
                }

                Section("Node status") {
                    LabeledContent("Reachable", value: chatModel.health == nil ? "No" : "Yes")
                    LabeledContent("Knowledge", value: chatModel.health?.knowledge.ready == true ? "Ready" : "Missing")
                    LabeledContent("Chat model", value: chatModel.health?.knowledge.chatModel ?? "—")
                    if let error = chatModel.lastError {
                        Text(error)
                            .font(.footnote)
                            .foregroundStyle(DAITheme.danger)
                    }
                    Button("Refresh health") {
                        Task { await chatModel.refreshHealth() }
                    }
                }
            }
            .scrollContentBackground(.hidden)
            .background(DAITheme.background.ignoresSafeArea())
            .navigationTitle("Settings")
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("Done") { dismiss() }
                        .foregroundStyle(DAITheme.signal)
                }
            }
        }
        .preferredColorScheme(.dark)
    }
}
