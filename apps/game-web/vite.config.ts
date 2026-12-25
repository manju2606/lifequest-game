import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Development: the game talks to the API through /api, so the browser needs no CORS setup.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { "/api": { target: process.env.LQ_API_URL ?? "http://127.0.0.1:8000", changeOrigin: false } },
  },
  build: { target: "es2022", chunkSizeWarningLimit: 1200 },
});
