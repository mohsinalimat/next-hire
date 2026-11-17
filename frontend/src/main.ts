import { createApp } from "vue";
import { Button, frappeRequest } from "frappe-ui";
import App from "./App.vue";
import { denyAppAccess } from "./data/boot";
import { installErrorHandler } from "./data/error";
import { installPageTitle } from "./data/pageTitle";
import { router } from "./router";
import "./style.css";

const app = createApp(App);
installErrorHandler(app);
// eslint-disable-next-line vue/no-reserved-component-names
app.component("Button", Button);

function start() {
  installPageTitle(router);
  app.use(router).mount("#app");
}

if (import.meta.env.DEV) {
  frappeRequest({
    url: "next_hire.www.next_hire.get_context_for_dev",
    method: "GET",
  })
    .then((values) => Object.assign(window, values as Record<string, unknown>))
    .catch((error: unknown) => {
      if ((error as { exc_type?: string }).exc_type === "PermissionError") {
        denyAppAccess();
      } else {
        console.error("Could not load boot data", error);
      }
    })
    .finally(start);
} else {
  start();
}
