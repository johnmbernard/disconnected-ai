import Foundation

enum ChatRole: String, Codable {
    case user
    case assistant
}

struct LocalSourceHit: Identifiable, Equatable {
    let id: UUID
    let title: String
    let snippet: String

    init(id: UUID = UUID(), title: String, snippet: String) {
        self.id = id
        self.title = title
        self.snippet = snippet
    }
}

struct ChatMessage: Identifiable, Equatable {
    let id: UUID
    let role: ChatRole
    var text: String
    var sources: [LocalSourceHit]
    var isPending: Bool

    init(
        id: UUID = UUID(),
        role: ChatRole,
        text: String,
        sources: [LocalSourceHit] = [],
        isPending: Bool = false
    ) {
        self.id = id
        self.role = role
        self.text = text
        self.sources = sources
        self.isPending = isPending
    }
}
