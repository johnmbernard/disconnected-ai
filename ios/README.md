# Disconnected AI — iOS app

Native SwiftUI client for the backpack/portable **Disconnected AI** node.

```
iPhone / iPad  ──LAN/Wi‑Fi──▶  portable node (Ollama + FAISS + FastAPI)
```

The heavy RAG stack stays on the node. The phone is the field UI.

## Requirements

- macOS with Xcode 15+
- [XcodeGen](https://github.com/yonaskolb/XcodeGen) (`brew install xcodegen`)
- A running Disconnected AI node API (this repo’s Python package)

## Generate & run

```bash
# On the portable node (Linux/macOS)
python -m disconnected_ai app --host 0.0.0.0 --port 7860 --knowledge-dir knowledge/kiwix --no-browser

# On your Mac
cd ios
xcodegen generate
open DisconnectedAI.xcodeproj
```

In the simulator, default node URL `http://127.0.0.1:7860` works if the API is on the same Mac.

On a physical device, open **Settings** in the app and set the node to the backpack machine’s LAN IP, e.g. `http://192.168.1.20:7860`.

## What the app does

- Checks `/api/health` for Ollama + knowledge-base readiness
- Sends questions to `/api/chat`
- Shows retrieved source titles/scores under each answer
- Stores node URL and top-k in `UserDefaults`

## Notes

- ATS allows local networking only (`NSAllowsLocalNetworking`)
- Local Network permission string is included for iOS 14+
- App icon slot is present; drop a 1024×1024 asset into `Assets.xcassets/AppIcon.appiconset` before TestFlight
