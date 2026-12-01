import Foundation

enum ChatRole: String, Codable {
    case user
    case assistant
}

struct ChatMessage: Identifiable, Equatable {
    let id: UUID
    let role: ChatRole
    var text: String
    var sources: [ChatSource]
    var isPending: Bool

    init(
        id: UUID = UUID(),
        role: ChatRole,
        text: String,
        sources: [ChatSource] = [],
        isPending: Bool = false
    ) {
        self.id = id
        self.role = role
        self.text = text
        self.sources = sources
        self.isPending = isPending
    }
}
