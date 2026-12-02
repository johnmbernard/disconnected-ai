# Disconnected AI — iOS app shell

SwiftUI client aimed at **App Store / TestFlight**. While online, the phone lists Synapse solution packages, downloads one, and **replaces** any prior install. Offline chat uses only the local package (KB + on-device model). **No cloud models at query time.** No GCP provisioning in this shell — the catalog is a mock registry backed by a bundled fixture.

```
Online:  Library → mock registry → download stub → verify → activate (replace)
Offline: Chat → local KB stub + packaged model placeholder
```

## Requirements

- macOS with **Xcode 15+**
- [XcodeGen](https://github.com/yonaskolb/XcodeGen) (`brew install xcodegen`)
- Apple Developer team (for device / TestFlight) — Beastnard’s account

## Open in Xcode

```bash
cd ios
xcodegen generate
open DisconnectedAI.xcodeproj
```

Then:

1. Select the **DisconnectedAI** scheme.
2. Pick an iPhone simulator, or a physical device with your Development Team set under Signing & Capabilities (`DEVELOPMENT_TEAM` in the project, or Xcode UI).
3. Run (⌘R).

### TestFlight / App Store path

1. Set a real Development Team and unique bundle id if needed (`com.disconnectedai.app`).
2. Add a 1024×1024 App Icon in `DisconnectedAI/Assets.xcassets/AppIcon.appiconset`.
3. **Product → Archive**, then distribute to TestFlight or App Store Connect.
4. `ITSAppUsesNonExemptEncryption` is already `false` for standard HTTPS-only export compliance.

## What this shell includes

| Area | Behavior |
|------|----------|
| **Library** | Online solution list from `MockSolutionRegistry` (General Knowledge + preview row for replace/upgrade). |
| **Download UX** | Progress sheet: download → verify checksums → activate → delete prior. |
| **Replace install** | `device_singleton` confirm dialog; prior active solution removed after successful activate. |
| **Offline chat** | Stub engine reads local `kb/chunks.json`; never calls a cloud LLM. Model `placeholder` is called out in replies. |
| **Fixture** | `Resources/Fixtures/general-knowledge-0.1.0` (same tree as `package/examples/…`). |

On-device layout (Application Support):

```
DisconnectedAI/
  active.json
  solutions/<slug>-<version>/
  staging/<download-id>/
```

## Out of scope (by design)

- GCP Cloud Store / signed download URLs (after paced auth walkthrough)
- Real on-device neural runtime (Core ML / MLX / etc.)
- Backpack LAN Ollama node as the primary field path

## Project layout

```
ios/
  project.yml                 # XcodeGen
  DisconnectedAI/
    DisconnectedAIApp.swift
    Info.plist
    PrivacyInfo.xcprivacy
    Models/
    Services/                 # registry, installer, offline chat, store
    Views/                    # Library, Download, Chat, About
    Theme/
    Resources/Fonts/
    Resources/Fixtures/
    Assets.xcassets/
```
