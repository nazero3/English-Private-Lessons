import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  base: process.env.VITE_BASE || "/",
  plugins: [react()],
  server: {
    port: 5174,
    proxy: {
      "/play": "http://127.0.0.1:8001",
      "/internal": "http://127.0.0.1:8001",
      "/health": "http://127.0.0.1:8001",
    },
  },
});
