import SwiftUI

@main
struct DisconnectedAIApp: App {
    @StateObject private var settings = AppSettings()
    @StateObject private var chatModel = ChatViewModel()

    var body: some Scene {
        WindowGroup {
            RootView()
                .environmentObject(settings)
                .environmentObject(chatModel)
                .preferredColorScheme(.dark)
                .task {
                    chatModel.bind(settings: settings)
                    await chatModel.refreshHealth()
                }
        }
    }
}
