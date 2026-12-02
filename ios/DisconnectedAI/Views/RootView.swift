import SwiftUI

struct RootView: View {
    @EnvironmentObject private var solutionStore: SolutionStore

    var body: some View {
        TabView {
            LibraryView()
                .tabItem {
                    Label("Library", systemImage: "square.stack.3d.up")
                }

            ChatView()
                .tabItem {
                    Label("Chat", systemImage: "bubble.left.and.bubble.right")
                }

            SettingsView()
                .tabItem {
                    Label("About", systemImage: "gearshape")
                }
        }
        .tint(DAITheme.signal)
        .background(AtmosphereBackground().ignoresSafeArea())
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
