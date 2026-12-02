import Combine
import Foundation

@MainActor
final class ChatViewModel: ObservableObject {
    @Published var messages: [ChatMessage] = []
    @Published var draft: String = ""
    @Published var statusMessage: String = "No solution installed"
    @Published var isBusy = false
    @Published var lastError: String?

    private let engine = OfflineChatEngine()
    private weak var store: SolutionStore?

    func bind(store: SolutionStore) {
        self.store = store
        refreshStatus()
    }

    func refreshStatus() {
        guard let store else {
            statusMessage = "No solution installed"
            return
        }
        if let manifest = store.activeManifest {
            let model = manifest.model.status == .placeholder ? "model placeholder" : "on-device model"
            statusMessage = "Offline · \(manifest.name) \(manifest.version) · \(model)"
        } else {
            statusMessage = "Install a solution to chat offline"
        }
    }

    var canChat: Bool {
        store?.hasActiveSolution == true
    }

    func sendDraft() async {
        let question = draft.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !question.isEmpty, !isBusy else { return }
        draft = ""
        await ask(question)
    }

    func ask(_ question: String) async {
        guard let store, let root = store.activeSolutionURL, let manifest = store.activeManifest else {
            lastError = "Install a solution first (Library tab)."
            statusMessage = "Install a solution to chat offline"
            return
        }
        guard !isBusy else { return }

        isBusy = true
        lastError = nil
        messages.append(ChatMessage(role: .user, text: question))
        let pendingID = UUID()
        messages.append(
            ChatMessage(
                id: pendingID,
                role: .assistant,
                text: "Searching local knowledge…",
                isPending: true
            )
        )

        do {
            let reply = try await engine.ask(
                question: question,
                solutionRoot: root,
                manifest: manifest
            )
            if let index = messages.firstIndex(where: { $0.id == pendingID }) {
                messages[index].text = reply.answer
                messages[index].sources = reply.sources
                messages[index].isPending = false
            }
        } catch {
            if let index = messages.firstIndex(where: { $0.id == pendingID }) {
                messages[index].text = error.localizedDescription
                messages[index].isPending = false
            }
            lastError = error.localizedDescription
        }

        isBusy = false
        refreshStatus()
    }

    func clearTranscript() {
        messages = []
    }
}
