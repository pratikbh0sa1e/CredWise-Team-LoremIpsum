import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import path from "path";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");

  return {
    plugins: [
      react(),
      // Replace %VITE_*% tokens in index.html
      {
        name: "html-env-replace",
        transformIndexHtml(html) {
          return html.replace(/%VITE_([^%]+)%/g, (_, key) => {
            return env[`VITE_${key}`] || "";
          });
        },
      },
    ],
    server: {
      port: 3000,
    },
    resolve: {
      alias: {
        "@": path.resolve(__dirname, "./src"),
      },
    },
    define: {
      global: "globalThis",
      "process.env": {},
    },
  };
});
