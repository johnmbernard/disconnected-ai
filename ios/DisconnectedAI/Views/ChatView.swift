import SwiftUI

struct ChatView: View {
    @EnvironmentObject private var chatModel: ChatViewModel
    @EnvironmentObject private var solutionStore: SolutionStore

    private let samplePrompts = [
        "What is in this knowledge base?",
        "Summarize the installed solution.",
        "Is inference running in the cloud?"
    ]

    var body: some View {
        NavigationStack {
            ZStack {
                AtmosphereBackground()
                VStack(spacing: 0) {
                    StatusBanner(
                        text: chatModel.statusMessage,
                        state: bannerState
                    )
                    .padding(.horizontal, 16)
                    .padding(.top, 8)

                    ScrollViewReader { proxy in
                        ScrollView {
                            LazyVStack(alignment: .leading, spacing: 14) {
                                if !chatModel.canChat {
                                    InstallHintView()
                                        .padding(.top, 28)
                                } else if chatModel.messages.isEmpty {
                                    EmptyStateView(prompts: samplePrompts) { prompt in
                                        Task { await chatModel.ask(prompt) }
                                    }
                                    .padding(.top, 28)
                                }

                                ForEach(chatModel.messages) { message in
                                    MessageBubble(message: message)
                                        .id(message.id)
                                }
                            }
                            .padding(.horizontal, 16)
                            .padding(.vertical, 12)
                        }
                        .onChange(of: chatModel.messages) { _, messages in
                            guard let last = messages.last else { return }
                            withAnimation(.easeOut(duration: 0.25)) {
                                proxy.scrollTo(last.id, anchor: .bottom)
                            }
                        }
                    }

                    ComposerBar(
                        text: $chatModel.draft,
                        isBusy: chatModel.isBusy || !chatModel.canChat,
                        onSend: {
                            Task { await chatModel.sendDraft() }
                        }
                    )
                    .padding(.horizontal, 12)
                    .padding(.bottom, 10)
                }
            }
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .principal) {
                    Text("Offline chat")
                        .font(DAITheme.brandFontCompact)
                        .foregroundStyle(DAITheme.ink)
                }
                ToolbarItem(placement: .topBarTrailing) {
                    Button {
                        chatModel.clearTranscript()
                    } label: {
                        Image(systemName: "trash")
                            .foregroundStyle(DAITheme.muted)
                    }
                    .accessibilityLabel("Clear chat")
                    .disabled(chatModel.messages.isEmpty)
                }
            }
        }
    }

    private var bannerState: StatusBanner.State {
        if chatModel.canChat { return .ok }
        if solutionStore.installProgress.phase == .failed { return .error }
        return .warn
    }
}

struct InstallHintView: View {
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("No solution on device.")
                .font(DAITheme.brandFontCompact)
                .foregroundStyle(DAITheme.ink)
            Text("Open Library, pick a Synapse package, and install it. Chat uses only the local KB + on-device model — never a cloud LLM.")
                .font(DAITheme.bodyFont)
                .foregroundStyle(DAITheme.muted)
                .fixedSize(horizontal: false, vertical: true)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

struct EmptyStateView: View {
    let prompts: [String]
    let onSelect: (String) -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Ready offline.")
                .font(DAITheme.brandFontCompact)
                .foregroundStyle(DAITheme.ink)
            Text("Answers come from the installed package on this phone. Cloud models are not used at query time.")
                .font(DAITheme.bodyFont)
                .foregroundStyle(DAITheme.muted)
                .fixedSize(horizontal: false, vertical: true)

            FlexiblePromptStack(prompts: prompts, onSelect: onSelect)
                .padding(.top, 8)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

struct FlexiblePromptStack: View {
    let prompts: [String]
    let onSelect: (String) -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            ForEach(prompts, id: \.self) { prompt in
                Button(prompt) { onSelect(prompt) }
                    .buttonStyle(PromptChipStyle())
            }
        }
    }
}

struct PromptChipStyle: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(DAITheme.captionFont)
            .foregroundStyle(DAITheme.ink)
            .padding(.horizontal, 14)
            .padding(.vertical, 10)
            .background(
                Capsule()
                    .stroke(DAITheme.line, lineWidth: 1)
                    .background(Capsule().fill(DAITheme.surface.opacity(configuration.isPressed ? 0.9 : 0.55)))
            )
            .scaleEffect(configuration.isPressed ? 0.98 : 1)
    }
}

struct MessageBubble: View {
    let message: ChatMessage

    var body: some View {
        HStack {
            if message.role == .user { Spacer(minLength: 40) }
            VStack(alignment: .leading, spacing: 10) {
                Text(message.text)
                    .font(DAITheme.bodyFont)
                    .foregroundStyle(message.isPending ? DAITheme.muted : DAITheme.ink)
                    .textSelection(.enabled)

                if !message.sources.isEmpty {
                    Divider().overlay(DAITheme.line)
                    ForEach(Array(message.sources.prefix(3).enumerated()), id: \.element.id) { index, source in
                        Text("[\(index + 1)] \(source.title)")
                            .font(DAITheme.captionFont)
                            .foregroundStyle(DAITheme.signal)
                    }
                }
            }
            .padding(14)
            .background(
                RoundedRectangle(cornerRadius: 16, style: .continuous)
                    .fill(message.role == .user ? DAITheme.surface : DAITheme.surface.opacity(0.92))
                    .overlay(
                        RoundedRectangle(cornerRadius: 16, style: .continuous)
                            .stroke(
                                message.role == .assistant ? DAITheme.signal.opacity(0.28) : DAITheme.line,
                                lineWidth: 1
                            )
                    )
            )
            if message.role == .assistant { Spacer(minLength: 40) }
        }
        .frame(maxWidth: .infinity, alignment: message.role == .user ? .trailing : .leading)
        .transition(.move(edge: .bottom).combined(with: .opacity))
    }
}

struct ComposerBar: View {
    @Binding var text: String
    let isBusy: Bool
    let onSend: () -> Void

    var body: some View {
        HStack(alignment: .bottom, spacing: 10) {
            TextField("Ask the local knowledge base…", text: $text, axis: .vertical)
                .font(DAITheme.bodyFont)
                .foregroundStyle(DAITheme.ink)
                .lineLimit(1...6)
                .disabled(isBusy)

            Button(action: onSend) {
                Text("Send")
                    .font(.custom("Syne", size: 16).weight(.bold))
                    .foregroundStyle(Color(red: 0.08, green: 0.07, blue: 0.05))
                    .padding(.horizontal, 16)
                    .padding(.vertical, 10)
                    .background(
                        Capsule().fill(
                            LinearGradient(
                                colors: [DAITheme.signal, Color(red: 0.72, green: 0.54, blue: 0.27)],
                                startPoint: .topLeading,
                                endPoint: .bottomTrailing
                            )
                        )
                    )
            }
            .disabled(isBusy || text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            .opacity(isBusy ? 0.55 : 1)
        }
        .padding(12)
        .background(
            RoundedRectangle(cornerRadius: 22, style: .continuous)
                .fill(DAITheme.surface.opacity(0.95))
                .overlay(
                    RoundedRectangle(cornerRadius: 22, style: .continuous)
                        .stroke(DAITheme.line, lineWidth: 1)
                )
        )
    }
}

struct StatusBanner: View {
    enum State { case ok, warn, error }

    let text: String
    let state: State

    var body: some View {
        HStack(spacing: 8) {
            Circle()
                .fill(color)
                .frame(width: 8, height: 8)
            Text(text)
                .font(DAITheme.captionFont)
                .foregroundStyle(color)
                .lineLimit(2)
            Spacer(minLength: 0)
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 8)
        .background(
            Capsule()
                .fill(DAITheme.surface.opacity(0.8))
                .overlay(Capsule().stroke(color.opacity(0.35), lineWidth: 1))
        )
    }

    private var color: Color {
        switch state {
        case .ok: return DAITheme.ok
        case .warn: return DAITheme.signal
        case .error: return DAITheme.danger
        }
    }
}
