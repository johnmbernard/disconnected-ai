import Foundation

struct HealthResponse: Codable, Equatable {
    struct OllamaStatus: Codable, Equatable {
        let ok: Bool
        let host: String
        let models: [String]
    }

    struct KnowledgeStatus: Codable, Equatable {
        let ready: Bool
        let dir: String
        let chunkCount: Int?
        let sourceType: String?
        let embedModel: String?
        let chatModel: String?

        enum CodingKeys: String, CodingKey {
            case ready
            case dir
            case chunkCount = "chunk_count"
            case sourceType = "source_type"
            case embedModel = "embed_model"
            case chatModel = "chat_model"
        }
    }

    let ok: Bool
    let version: String?
    let ollama: OllamaStatus
    let knowledge: KnowledgeStatus
}

struct ChatRequestBody: Codable {
    let question: String
    let topK: Int?

    enum CodingKeys: String, CodingKey {
        case question
        case topK = "top_k"
    }
}

struct ChatSource: Codable, Identifiable, Equatable {
    var id: String { "\(title ?? path ?? source)-\(chunkIndex)-\(score)" }

    let score: Double
    let title: String?
    let path: String?
    let source: String
    let text: String
    let chunkIndex: Int

    enum CodingKeys: String, CodingKey {
        case score
        case title
        case path
        case source
        case text
        case chunkIndex = "chunk_index"
    }
}

struct ChatResponse: Codable, Equatable {
    let question: String
    let answer: String
    let sources: [ChatSource]
}

struct APIErrorPayload: Codable {
    let detail: String?
}
