# TestFlight from Windows (no Mac required)

This checklist gets **Disconnected AI** onto your iPhone using only a browser + GitHub Actions (Apple’s macOS runners do the Xcode work). You need an active **Apple Developer Program** membership and an iPhone.

You will **never** paste secret values into chat or into this repo. Put them only in GitHub **Settings → Secrets and variables → Actions**.

---

## What you will end up with

1. An App ID / bundle id registered with Apple  
2. An App Store Connect app record  
3. An App Store Connect API key (Issuer ID, Key ID, `.p8` file)  
4. Four required GitHub secrets (plus optional ones)  
5. A GitHub Actions run that uploads a build to TestFlight  
6. The app installed on your iPhone via the TestFlight app  

Default bundle id in this repo: **`com.disconnectedai.app`**  
If Apple says that id is taken, pick another (for example `com.yourname.disconnectedai`) and use that everywhere below, including the optional `APP_BUNDLE_ID` secret.

---

## 1. Register the App ID (bundle id)

1. Open [developer.apple.com/account](https://developer.apple.com/account) and sign in.  
2. Go to **Certificates, Identifiers & Profiles** → **Identifiers**.  
3. Click **+** → **App IDs** → Continue.  
4. Type: **App**. Continue.  
5. Description: `Disconnected AI`.  
6. Bundle ID: **Explicit** → enter `com.disconnectedai.app` (or your chosen id).  
7. Capabilities: leave defaults unless you know you need more. Continue → Register.

---

## 2. Create the App Store Connect app record

1. Open [appstoreconnect.apple.com](https://appstoreconnect.apple.com) → **Apps** → **+** → **New App**.  
2. Platforms: **iOS**.  
3. Name: something unique (for example `Disconnected AI`).  
4. Primary language: your choice.  
5. Bundle ID: select the App ID from step 1.  
6. SKU: any internal code (for example `disconnected-ai-ios`).  
7. User Access: Full Access is fine for a solo account. Create.

You do **not** need screenshots or App Review text to use **TestFlight Internal Testing**.

---

## 3. Create an App Store Connect API key

This is how GitHub Actions talks to Apple without your Apple ID password.

1. In App Store Connect: **Users and Access** → **Integrations** → **App Store Connect API** (wording may be **Keys**).  
2. Click **Generate API Key** (or **+**).  
3. Name: `GitHub Actions TestFlight`.  
4. Access: **Admin** (needed so CI can create/download a distribution certificate and provisioning profile).  
   - If you refuse Admin, use the optional manual cert/profile secrets in section 5 instead, and an **App Manager** key can still upload builds.  
5. Generate. **Download the `.p8` file once** — Apple will not show it again. Store it somewhere safe on your PC.  
6. Note on the same page:  
   - **Issuer ID** (UUID at the top of the keys page)  
   - **Key ID** (for this key)

You will add these three values as GitHub secrets in section 5. Do not commit the `.p8` file.

---

## 4. Find your Team ID

1. [developer.apple.com/account](https://developer.apple.com/account) → **Membership details**.  
2. Copy **Team ID** (10 characters). That becomes `APPLE_TEAM_ID`.

---

## 5. Distribution certificate & profile (usually automatic)

**Default path (recommended):** do nothing here.  
The workflow’s Fastlane lane creates/downloads an **Apple Distribution** certificate and an **App Store** provisioning profile using your API key (no Fastlane Match, no Mac).

**If that fails** (common cause: your team already has the maximum number of Distribution certificates):

1. In Certificates, Identifiers & Profiles → **Certificates**, revoke an unused **Apple Distribution** certificate you no longer need, then re-run the workflow, **or**  
2. Use the optional secrets below (manual `.p12` + profile). Creating a `.p12` without a Mac is awkward; prefer revoking a stale cert and letting CI recreate one.

Optional secrets (only if you already have files):

| Secret | Meaning |
|--------|---------|
| `DIST_CERT_P12` | Base64 of your Apple Distribution `.p12` |
| `DIST_CERT_PASSWORD` | Password for that `.p12` |
| `PROVISIONING_PROFILE_BASE64` | Base64 of the App Store `.mobileprovision` for this bundle id |

On Windows PowerShell, base64 encode a file with:

```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("C:\path\to\file.p12"))
```

---

## 6. GitHub repo secrets (exact names)

Repo: **johnmbernard/disconnected-ai**  
Path: **Settings → Secrets and variables → Actions → New repository secret**

### Required

| Secret name | What to paste |
|-------------|----------------|
| `ASC_KEY_ID` | Key ID from the API key |
| `ASC_ISSUER_ID` | Issuer ID (UUID) from the API keys page |
| `ASC_KEY_P8` | Full contents of the `.p8` file (including `-----BEGIN PRIVATE KEY-----` / `END` lines) |
| `APPLE_TEAM_ID` | Your 10-character Team ID |

### Optional

| Secret name | When to set it |
|--------------|----------------|
| `APP_BUNDLE_ID` | If not using `com.disconnectedai.app` |
| `DIST_CERT_P12` | Manual signing (base64 `.p12`) |
| `DIST_CERT_PASSWORD` | Password for that `.p12` |
| `PROVISIONING_PROFILE_BASE64` | Manual App Store profile (base64) |

Never put these values in issues, PRs, or chat.

---

## 7. Run the workflow

1. On GitHub open the branch that contains this workflow (this TestFlight CI PR, or `main` after merge).  
2. **Actions** → **iOS TestFlight** → **Run workflow**.  
3. Choose the branch. Leave **skip_upload** unchecked to upload to TestFlight.  
4. Run workflow. Wait for **Archive and upload to TestFlight** (macos-15).  

You can also push a tag:

```text
ios-v0.1.0
```

That triggers the same upload job.

**Pull requests that touch `ios/`** only run **Simulator compile check** (no secrets, no upload). That job is how we verify the project compiles without Apple credentials.

---

## 8. Add yourself as an internal tester

1. App Store Connect → your app → **TestFlight**.  
2. Wait until the build finishes processing (email + status on the build). First build can take 5–30+ minutes.  
3. **Internal Testing**: create a group if needed, add your Apple ID, add the new build to the group.  
4. On the iPhone: install **TestFlight** from the App Store, sign in with the same Apple ID, accept the invite (email or App Store Connect), install **Disconnected AI**.

Internal testers must be users on your App Store Connect team (Users and Access). For a solo paid account, that is usually just you.

---

## 9. What this automation does / does not do

**Does**

- Install XcodeGen, generate `DisconnectedAI.xcodeproj` from `ios/project.yml`  
- Auto-increment build number (`max(GITHUB_RUN_NUMBER, latest TestFlight build + 1)`)  
- Sign with a Distribution cert + App Store profile (API-created or from optional secrets)  
- Upload the IPA to TestFlight  

**Does not**

- Submit the app for App Review / public App Store release  
- Create your Apple Developer membership or App Store Connect users for you  
- Use cloud models or GCP  
- Require a Mac or Xcode on your PC  

---

## Troubleshooting (plain language)

| Symptom | Likely fix |
|---------|------------|
| Workflow fails “Missing required GitHub secret” | Add the four required secrets; names must match exactly |
| Certificate / “maximum number” errors | Revoke an unused Distribution cert, or supply `DIST_CERT_*` secrets |
| Bundle id / App ID errors | Register the id in Certificates → Identifiers; match `APP_BUNDLE_ID` |
| Upload OK but no build in TestFlight | Wait for processing; check email for missing compliance answers (`ITSAppUsesNonExemptEncryption` is already `false` in the app) |
| Can’t install on iPhone | Confirm Internal Testing group includes your Apple ID and the build; install Apple’s TestFlight app first |
| Simulator job red on a PR | Open the job log; fix Swift/XcodeGen issues — that job needs no secrets |

---

## Honesty note

Without your real Apple credentials, agents can only verify the **simulator compile** path in CI. Signing and TestFlight upload can only be confirmed after you add the secrets and run **Archive and upload to TestFlight** once.
