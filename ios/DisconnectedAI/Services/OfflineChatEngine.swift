import Foundation

struct OfflineChatReply: Equatable {
    let answer: String
    let sources: [LocalSourceHit]
}

/// On-device ask path stub. Never calls cloud models.
/// When the packaged model is `placeholder`, returns a local KB-aware stub reply.
struct OfflineChatEngine: Sendable {
    func ask(question: String, solutionRoot: URL, manifest: SolutionManifest) async throws -> OfflineChatReply {
        try await Task.sleep(nanoseconds: 280_000_000)

        let chunkCount = countChunks(solutionRoot: solutionRoot)
        let hits = loadLocalHits(question: question, solutionRoot: solutionRoot)
        let modelNote: String
        switch manifest.model.status {
        case .placeholder:
            modelNote = "On-device model is still a package placeholder — no neural inference yet."
        case .ready:
            modelNote = "On-device model marked ready; runtime wiring lands in a later workstream."
        }

        if hits.isEmpty {
            let kbNote = chunkCount == 0
                ? "Local kb/chunks.json is empty in this package (scaffold fixture)."
                : "No local KB passages matched “\(question)”."
            return OfflineChatReply(
                answer: """
                Offline stub — \(kbNote)

                Active solution: \(manifest.name) \(manifest.version) · \(chunkCount) chunks.
                \(modelNote)

                Field inference stays on-device; this app never sends queries to a cloud model.
                """,
                sources: []
            )
        }

        let bullets = hits.prefix(3).enumerated().map { index, hit in
            "[\(index + 1)] \(hit.title): \(hit.snippet)"
        }.joined(separator: "\n")

        return OfflineChatReply(
            answer: """
            Offline stub answer from the installed package (no cloud).

            \(modelNote)

            Local KB hits:
            \(bullets)
            """,
            sources: Array(hits.prefix(3))
        )
    }

    private func countChunks(solutionRoot: URL) -> Int {
        let chunksURL = solutionRoot.appendingPathComponent("kb/chunks.json")
        guard let data = try? Data(contentsOf: chunksURL),
              let chunks = try? JSONDecoder().decode([KBChunk].self, from: data)
        else {
            return 0
        }
        return chunks.count
    }

    private func loadLocalHits(question: String, solutionRoot: URL) -> [LocalSourceHit] {
        let chunksURL = solutionRoot.appendingPathComponent("kb/chunks.json")
        guard let data = try? Data(contentsOf: chunksURL),
              let chunks = try? JSONDecoder().decode([KBChunk].self, from: data)
        else {
            return []
        }

        let terms = question
            .lowercased()
            .split(whereSeparator: { !$0.isLetter && !$0.isNumber })
            .map(String.init)
            .filter { $0.count > 2 }

        let scored: [(KBChunk, Int)] = chunks.map { chunk in
            let hay = "\(chunk.title ?? "") \(chunk.text)".lowercased()
            let score = terms.reduce(0) { partial, term in
                partial + (hay.contains(term) ? 1 : 0)
            }
            return (chunk, score)
        }

        let matched = scored
            .filter { $0.1 > 0 }
            .sorted { $0.1 > $1.1 }
            .map(\.0)

        let chosen = matched.isEmpty ? Array(chunks.prefix(2)) : Array(matched.prefix(3))
        return chosen.map { chunk in
            let snippet = String(chunk.text.prefix(160))
                .replacingOccurrences(of: "\n", with: " ")
            return LocalSourceHit(
                title: chunk.title ?? chunk.path ?? chunk.source,
                snippet: snippet
            )
        }
    }
}

private struct KBChunk: Codable {
    let id: String?
    let text: String
    let source: String
    let title: String?
    let path: String?
    let chunk_index: Int?
}
