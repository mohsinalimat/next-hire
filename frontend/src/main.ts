import { createApp } from "vue";
import { frappeRequest } from "frappe-ui";
import App from "./App.vue";
import { installErrorHandler } from "./data/error";
import { router } from "./router";
import "./style.css";

const app = createApp(App);
installErrorHandler(app);

function start() {
  app.use(router).mount("#app");
}

if (import.meta.env.DEV) {
  frappeRequest({
    url: "next_hire.www.next_hire.get_context_for_dev",
    method: "GET",
  })
    .then((values) => Object.assign(window, values as Record<string, unknown>))
    .catch((error: unknown) => console.error("Could not load boot data", error))
    .finally(start);
} else {
  start();
}
