import Foundation

enum NodeClientError: LocalizedError {
    case invalidBaseURL
    case httpStatus(Int, String)
    case decoding
    case transport(String)

    var errorDescription: String? {
        switch self {
        case .invalidBaseURL:
            return "Node URL is invalid. Check Settings."
        case let .httpStatus(code, detail):
            return "Node error (\(code)): \(detail)"
        case .decoding:
            return "Could not read the node response."
        case let .transport(message):
            return message
        }
    }
}

actor NodeClient {
    func health(baseURL: URL) async throws -> HealthResponse {
        let url = baseURL.appending(path: "api/health")
        var request = URLRequest(url: url)
        request.httpMethod = "GET"
        request.timeoutInterval = 8
        return try await decode(HealthResponse.self, request: request)
    }

    func chat(baseURL: URL, question: String, topK: Int) async throws -> ChatResponse {
        let url = baseURL.appending(path: "api/chat")
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.timeoutInterval = 180
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try JSONEncoder().encode(
            ChatRequestBody(question: question, topK: topK)
        )
        return try await decode(ChatResponse.self, request: request)
    }

    private func decode<T: Decodable>(_ type: T.Type, request: URLRequest) async throws -> T {
        do {
            let (data, response) = try await URLSession.shared.data(for: request)
            guard let http = response as? HTTPURLResponse else {
                throw NodeClientError.transport("Unexpected response from node.")
            }
            guard (200..<300).contains(http.statusCode) else {
                let detail = (try? JSONDecoder().decode(APIErrorPayload.self, from: data))?.detail
                    ?? String(data: data, encoding: .utf8)
                    ?? "Unknown error"
                throw NodeClientError.httpStatus(http.statusCode, detail)
            }
            do {
                return try JSONDecoder().decode(T.self, from: data)
            } catch {
                throw NodeClientError.decoding
            }
        } catch let error as NodeClientError {
            throw error
        } catch {
            throw NodeClientError.transport(error.localizedDescription)
        }
    }
}
