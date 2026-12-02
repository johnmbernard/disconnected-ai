import SwiftUI

@main
struct DisconnectedAIApp: App {
    @StateObject private var settings = AppSettings()
    @StateObject private var solutionStore = SolutionStore()
    @StateObject private var chatModel = ChatViewModel()
    @StateObject private var libraryModel = LibraryViewModel()

    var body: some Scene {
        WindowGroup {
            RootView()
                .environmentObject(settings)
                .environmentObject(solutionStore)
                .environmentObject(chatModel)
                .environmentObject(libraryModel)
                .preferredColorScheme(.dark)
                .task {
                    chatModel.bind(store: solutionStore)
                    libraryModel.bind(store: solutionStore, settings: settings)
                    await libraryModel.refresh()
                    chatModel.refreshStatus()
                }
                .onChange(of: solutionStore.active) { _, _ in
                    chatModel.refreshStatus()
                }
        }
    }
}
