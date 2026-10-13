import { defineConfig, loadEnv } from "vite";
import vue from "@vitejs/plugin-vue";
import frappeui from "frappe-ui/vite";
import { APP_ROUTE } from "./src/constants";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd());
  let proxyConfig = {};

  if (env.VITE_SITE_NAME && env.VITE_SITE_PORT) {
    proxyConfig = {
      "^/(desk|app|login|api|assets|files|private)": {
        target: `http://${env.VITE_SITE_NAME}:${env.VITE_SITE_PORT}`,
        ws: true,
        changeOrigin: true,
        secure: false,
      },
    };
  } else if (mode === "development") {
    console.warn(
      "No API proxy: set VITE_SITE_NAME and VITE_SITE_PORT in frontend/.env (see .env.example)."
    );
  }

  return {
    plugins: [
      ...frappeui({
        frontendRoute: APP_ROUTE,
        frappeProxy: false,
        jinjaBootData: true,
      }).filter((plugin) => plugin?.name !== "frappeui-site-banner-plugin"),
      vue(),
    ],
    optimizeDeps: {
      exclude: ["frappe-ui/experimental", "frappe-ui/charts"],
    },
    server: {
      port: 5173,
      proxy: proxyConfig,
    },
  };
});
