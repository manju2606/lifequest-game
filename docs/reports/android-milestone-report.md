# Android milestone report

Scope: wrap the LifeQuest web app as an Android app and run it on a device, following the web-first decision (G-01, G-08).

## Built

- Capacitor 9 with the Android platform (`apps/game-web/android`), app id `app.lifequest.game`.
- Dev and release modes. Dev loads the Vite dev server over the LAN and proxies `/api`. Release bundles the web app and calls `VITE_API_BASE` over HTTPS. Cleartext is enabled only in dev mode.
- Dev addresses come from the environment and are never committed. A production bundle was checked to contain no dev address.
- Scripts: `android:add`, `android:sync`, `android:dev-sync`.

## Verified on the emulator (Medium Phone, Android 37, Google Play image)

| Check | Result |
|---|---|
| Debug build (`assembleDebug`) | Passed |
| Install and launch | Passed |
| Home page in the WebView | Passed |
| Parent sign-in through the real API | Passed |
| Add child profile | Passed |
| Start play session; 3D city, HUD, Lumi, controls render | Passed |
| Joystick moves the character | Passed |
| Web tests: API 31 tests; web typecheck and build | Passed (API suite is unchanged by this milestone) |

## Problems found

1. **WebView could not reach `10.0.2.2`.** The emulator's Chrome could, but the app's WebView timed out. Fixed by loading the dev server by the host's LAN address (G-12). Root cause not yet found.
2. **Blank screen and a stalled sign-in.** Both came from problem 1: the app was calling the API across origins through `10.0.2.2`.
3. **Hair rendered as a visor over the face** in the 3D avatar. Fixed by using a hemisphere above the head.
4. **Accidental navigation.** A "back" key press closed the app during testing. Test-script mistake, not an app defect.

## Not done in this milestone

- Physical Android device test. Only the emulator was used, with software graphics, so frame rate, touch feel, battery and heat are unmeasured.
- Release build, signing and store listing. The release APK needs a keystore and an HTTPS API.
- The quest flow on the device (accepting and completing a quest) was not run on the phone. The same flow passes in the API tests and the headless browser check.
- Android build in CI. The workflow builds the web app and Docker images, not the APK.
- Performance measurements against the targets in the roadmap.

## Next steps

1. Connect a physical phone and repeat the checks above, plus one full quest.
2. Measure frame rate and cold start on a mid-range device.
3. Create a release keystore, build against the HTTPS API, and measure the APK size.
