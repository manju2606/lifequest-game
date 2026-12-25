// Dev only: sync the Android project so the app loads the Vite dev server (see capacitor.config.ts).
// Requires LQ_ANDROID_DEV_URL (the address the device uses for the dev server) and LQ_ANDROID_DEV_HOSTS
// (the same host, for Vite's allowed hosts). Example, PowerShell:
//   $env:LQ_ANDROID_DEV_URL = "http://<your-LAN-IP>:5173"; $env:LQ_ANDROID_DEV_HOSTS = "<your-LAN-IP>"
//   $env:LQ_ANDROID_DEV = "1"; $env:LQ_API_URL = "http://127.0.0.1:8201"; npm run dev
//   (another window) npm run android:dev-sync
import { spawnSync } from "node:child_process";

if (!process.env.LQ_ANDROID_DEV_URL) {
  console.error("Set LQ_ANDROID_DEV_URL to the dev server address the device can reach.");
  process.exit(1);
}
const env = { ...process.env, LQ_ANDROID_DEV: "1" };
const result = spawnSync("npx", ["cap", "sync", "android"], { stdio: "inherit", env, shell: true });
if (result.status !== 0) process.exit(result.status ?? 1);
console.log(`Synced. The app loads ${env.LQ_ANDROID_DEV_URL}`);
