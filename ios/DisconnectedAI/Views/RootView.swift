import SwiftUI

struct RootView: View {
    @EnvironmentObject private var chatModel: ChatViewModel
    @State private var showSettings = false

    var body: some View {
        NavigationStack {
            ZStack {
                AtmosphereBackground()
                ChatView()
            }
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .principal) {
                    Text("Disconnected AI")
                        .font(DAITheme.brandFontCompact)
                        .foregroundStyle(DAITheme.ink)
                }
                ToolbarItem(placement: .topBarTrailing) {
                    Button {
                        showSettings = true
                    } label: {
                        Image(systemName: "slider.horizontal.3")
                            .foregroundStyle(DAITheme.signal)
                    }
                    .accessibilityLabel("Settings")
                }
            }
            .sheet(isPresented: $showSettings) {
                SettingsView()
            }
        }
    }
}

struct AtmosphereBackground: View {
    var body: some View {
        ZStack {
            DAITheme.background.ignoresSafeArea()
            RadialGradient(
                colors: [
                    DAITheme.signal.opacity(0.18),
                    .clear
                ],
                center: .topLeading,
                startRadius: 20,
                endRadius: 420
            )
            .ignoresSafeArea()
            RadialGradient(
                colors: [
                    Color(red: 0.20, green: 0.35, blue: 0.28).opacity(0.35),
                    .clear
                ],
                center: .topTrailing,
                startRadius: 10,
                endRadius: 380
            )
            .ignoresSafeArea()
        }
    }
}
