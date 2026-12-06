import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Proxying /api keeps the browser same-origin with the API, so the SameSite=Strict
// refresh cookie works and no CORS configuration is needed.
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://localhost:8000" } },
});
