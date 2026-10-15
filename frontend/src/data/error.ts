import { ref, type App } from "vue";

/** The error that stopped the app. When set, App.vue shows the error page. */
export const appError = ref<unknown>(null);

export function showErrorPage(error: unknown) {
  console.error(error);
  appError.value = error;
}

export function installErrorHandler(app: App) {
  app.config.errorHandler = (error) => showErrorPage(error);
}
