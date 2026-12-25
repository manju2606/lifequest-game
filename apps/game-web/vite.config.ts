import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Development: the game talks to the API through /api (Vite proxy), so the browser never needs CORS.
// LQ_ANDROID_DEV=1 lets a device load this server. LQ_ANDROID_DEV_HOSTS is a comma-separated list of the
// host names/IPs the device uses (set in your shell, not committed).
const androidDev = process.env.LQ_ANDROID_DEV === "1";
const androidHosts = (process.env.LQ_ANDROID_DEV_HOSTS ?? "").split(",").map((h) => h.trim()).filter(Boolean);

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    host: androidDev ? "0.0.0.0" : undefined,
    allowedHosts: androidDev ? ["localhost", "127.0.0.1", ...androidHosts] : undefined,
    // The native project and its build output are not web sources; watching them causes reload loops.
    watch: { ignored: ["**/android/**", "**/dist/**"] },
    proxy: { "/api": { target: process.env.LQ_API_URL ?? "http://127.0.0.1:8000", changeOrigin: false } },
  },
  build: { target: "es2022", chunkSizeWarningLimit: 1200 },
});
