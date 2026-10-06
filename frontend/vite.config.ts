import { defineConfig, loadEnv } from "vite";
import vue from "@vitejs/plugin-vue";
import frappeui from "frappe-ui/vite";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd());
  let proxyConfig = {};

  if (env.VITE_SITE_NAME && env.VITE_SITE_PORT) {
    proxyConfig = {
      "^/(app|api|assets|files|private)": {
        target: `http://${env.VITE_SITE_NAME}:${env.VITE_SITE_PORT}`,
        ws: true,
        changeOrigin: true,
        secure: false,
      },
    };
  }

  return {
    plugins: [
      frappeui({
        frontendRoute: "/next-hire",
        frappeProxy: false,
        jinjaBootData: true,
      }),
      vue(),
    ],
    server: {
      port: 5173,
      proxy: proxyConfig,
    },
  };
});
