import type { CapacitorConfig } from "@capacitor/cli";

// Production: the web build is bundled in the app and calls the HTTPS API (no cleartext).
// Development (LQ_ANDROID_DEV=1): the app loads the Vite dev server on the host from the emulator's
// address, and /api goes through Vite's proxy. Cleartext is only ever enabled in this dev mode.
const dev = process.env.LQ_ANDROID_DEV === "1";
// Set LQ_ANDROID_DEV_URL to the dev server address the device can reach, e.g. http://<your-LAN-IP>:5173.
// It is never committed: keep the address in your shell environment only.
const devUrl = process.env.LQ_ANDROID_DEV_URL;

const config: CapacitorConfig = {
  appId: "app.lifequest.game",
  appName: "LifeQuest",
  webDir: "dist",
  android: { allowMixedContent: false },
  ...(dev && devUrl
    ? { server: { url: devUrl, cleartext: true } }
    : {}),
};

export default config;
