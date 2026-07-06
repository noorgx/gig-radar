import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Backend origin is configurable so nothing is hardcoded: set VITE_BACKEND_URL to override.
export default defineConfig(({ mode }) => ({
  plugins: [react()],
  server: {
    proxy: {
      "/api": {
        target: process.env.VITE_BACKEND_URL ?? "http://127.0.0.1:8600",
        changeOrigin: true,
      },
    },
  },
}));
