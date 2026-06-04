import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The cockpit talks to the FastAPI backend at :8000. In dev, Vite proxies
// /api so the app can use same-origin relative URLs everywhere. In production
// the cockpit is served by nginx, which proxies /api to the api container.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
  build: { outDir: "dist", sourcemap: true },
});
