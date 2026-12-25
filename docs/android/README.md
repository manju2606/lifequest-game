# Android app

The Android app is the same web app in a native shell (Capacitor 9, decision G-08 in `docs/decisions/decisions.md`). The app id is `app.lifequest.game`.

## Build the release bundle

The release build calls the API over HTTPS. Cleartext is off.

```powershell
cd apps\game-web
npm ci
$env:VITE_API_BASE = "https://api.example.org/api/v1"   # set to your HTTPS API origin
npm run build
npx cap sync android
cd android
.\gradlew.bat assembleRelease
```

`VITE_API_BASE` is required for a device build. Without it, the app calls `/api/v1` on its own origin, which does not exist inside the APK. The release APK is not signed yet; signing is a release step that needs a keystore.

## Develop against a local API on an Android device

Development loads the Vite dev server from the host, so `/api` goes through Vite's proxy and the WebView never calls the API directly. This is the mode that was tested.

1. Find the host's LAN IP address (`ipconfig`). The phone and the PC must be on the same network.
2. Start the API (Docker Compose or local uvicorn on port 8201).
3. In PowerShell, in `apps\game-web`:
   ```powershell
   $env:LQ_ANDROID_DEV = "1"
   $env:LQ_ANDROID_DEV_HOSTS = "<your-LAN-IP>"
   $env:LQ_API_URL = "http://127.0.0.1:8201"
   npm run dev
   ```
4. In a second window:
   ```powershell
   $env:LQ_ANDROID_DEV_URL = "http://<your-LAN-IP>:5173"
   npm run android:dev-sync
   cd android
   .\gradlew.bat assembleDebug
   ```
5. Install with `adb install -r app\build\outputs\apk\debug\app-debug.apk`, then launch `app.lifequest.game`.

Do not commit these addresses. They are read from the environment.

### Emulator note

The Android emulator's `10.0.2.2` alias reaches the host from the device's Chrome, but **the app's WebView could not connect to it** on the build machine (connection timed out). The LAN address worked. Use the LAN address with the emulator too, or find the WebView's reason before relying on `10.0.2.2`.

## Verified on the build machine

Emulator: Medium Phone, Android 37 (API 37.0), Google Play image, x86_64, software graphics (`swiftshader_indirect`).

| Check | Result |
|---|---|
| `assembleDebug` (first build, dev config) | Passed (9 min, dependencies downloaded) |
| `assembleDebug` after dev-config change | Passed (27 s) |
| App installs and launches | Passed |
| Home page renders inside the WebView | Passed |
| Parent sign-in against the real API (through the dev server proxy) | Passed; dashboard loaded |
| Add a child profile from the phone | Passed (AndroidKid, age 7) |
| Start a play session | Passed; 3D city renders with HUD, Lumi, joystick, Jump and Interact |
| Joystick moves the character | Passed (drag upward, view moves forward) |

Not verified: a physical phone, frame rate and battery, the quest flow on the device, the release build, and signing. Those are the next steps of this milestone.

## Performance targets (not yet measured)

These are the targets from the roadmap. Measure them on two devices before claiming them:
- 30 fps on a mid-range phone while exploring the city.
- Cold start to the city within 6 seconds on Wi-Fi.
- Download under 60 MB.

The debug APK is about 5 MB before the web bundle is compressed; the release size still needs measuring.
