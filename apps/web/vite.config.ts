import { fileURLToPath, URL } from "node:url";
import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// Ports are configurable so they can move when the defaults are taken by another
// service. Values can come from the shell or from apps/web/.env.local, e.g.
//   GST_API_TARGET=http://localhost:8010
//   GST_WEB_PORT=5175
// Defaults match the README (API on :8000, dev server on :5173).
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const apiTarget =
    env.GST_API_TARGET ?? process.env.GST_API_TARGET ?? "http://localhost:8000";
  const devPort = Number(
    env.GST_WEB_PORT ?? process.env.GST_WEB_PORT ?? 5173,
  );

  return {
    plugins: [react(), tailwindcss()],
    resolve: {
      alias: {
        "@": fileURLToPath(new URL("./src", import.meta.url)),
      },
    },
    server: {
      port: devPort,
      proxy: {
        "/api": {
          target: apiTarget,
          changeOrigin: true,
        },
      },
    },
  };
});
