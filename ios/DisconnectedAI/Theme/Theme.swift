import SwiftUI

enum DAITheme {
    static let background = Color(red: 0.05, green: 0.07, blue: 0.06)
    static let surface = Color(red: 0.08, green: 0.12, blue: 0.10)
    static let ink = Color(red: 0.91, green: 0.93, blue: 0.90)
    static let muted = Color(red: 0.58, green: 0.63, blue: 0.60)
    static let signal = Color(red: 0.78, green: 0.64, blue: 0.42)
    static let ok = Color(red: 0.50, green: 0.75, blue: 0.60)
    static let danger = Color(red: 0.82, green: 0.48, blue: 0.42)
    static let line = Color.white.opacity(0.12)

    static var brandFont: Font {
        .custom("Syne", size: 36).weight(.bold)
    }

    static var brandFontCompact: Font {
        .custom("Syne", size: 28).weight(.bold)
    }

    static var bodyFont: Font {
        .custom("IBM Plex Sans", size: 16)
    }

    static var captionFont: Font {
        .custom("IBM Plex Sans", size: 13)
    }
}
