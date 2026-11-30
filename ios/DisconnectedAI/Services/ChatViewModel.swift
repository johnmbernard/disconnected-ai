import Combine
import Foundation

@MainActor
final class ChatViewModel: ObservableObject {
    @Published var messages: [ChatMessage] = []
    @Published var draft: String = ""
    @Published var health: HealthResponse?
    @Published var statusMessage: String = "Checking node…"
    @Published var isBusy = false
    @Published var lastError: String?

    private let client = NodeClient()
    private weak var settings: AppSettings?

    func bind(settings: AppSettings) {
        self.settings = settings
    }

    var isNodeReady: Bool {
        health?.ok == true
    }

    func refreshHealth() async {
        guard let settings, let baseURL = settings.normalizedBaseURL else {
            statusMessage = "Set a valid node URL in Settings"
            health = nil
            return
        }

        do {
            let response = try await client.health(baseURL: baseURL)
            health = response
            if response.ok {
                let chunks = response.knowledge.chunkCount.map { " · \($0) chunks" } ?? ""
                statusMessage = "Node online\(chunks)"
            } else if !response.knowledge.ready {
                statusMessage = "Knowledge missing — run ingest on the node"
            } else if !response.ollama.ok {
                statusMessage = "Ollama unreachable on the node"
            } else {
                statusMessage = "Node partially ready"
            }
            lastError = nil
        } catch {
            health = nil
            statusMessage = "Node unreachable"
            lastError = error.localizedDescription
        }
    }

    func sendDraft() async {
        let question = draft.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !question.isEmpty, !isBusy else { return }
        draft = ""
        await ask(question)
    }

    func ask(_ question: String) async {
        guard let settings, let baseURL = settings.normalizedBaseURL else {
            lastError = "Set a valid node URL in Settings"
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
                text: "Retrieving local knowledge…",
                isPending: true
            )
        )

        do {
            let response = try await client.chat(
                baseURL: baseURL,
                question: question,
                topK: settings.topK
            )
            if let index = messages.firstIndex(where: { $0.id == pendingID }) {
                messages[index].text = response.answer
                messages[index].sources = response.sources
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
    }
}
