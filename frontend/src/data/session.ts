import { toast } from "frappe-ui";
import { GUEST, LOGIN_ROUTE } from "../constants";

export const SESSION_ENDED_MESSAGE = "Your session has ended. Log in again.";
const SESSION_TOAST_ID = "session-ended";

type ServerError = { exc_type?: string; type?: string; status?: number };

export function isSessionEnded(error: unknown): boolean {
  if (!error || typeof error !== "object") return false;
  const { exc_type, type, status } = error as ServerError;
  const kind = exc_type ?? type;
  if (kind === "SessionExpired") return true;
  return (kind === "PermissionError" || status === 403) && !cookieUser();
}

export function showSessionEnded(): void {
  toast.error(SESSION_ENDED_MESSAGE, {
    id: SESSION_TOAST_ID,
    duration: Infinity,
    action: { label: "Log in", onClick: goToLogin },
  });
}

export function goToLogin(): void {
  const { pathname, search } = window.location;
  if (pathname.startsWith(LOGIN_ROUTE)) return;
  window.location.href = `${LOGIN_ROUTE}?redirect-to=${encodeURIComponent(
    pathname + search
  )}`;
}

function cookieUser(): string | null {
  const user = new URLSearchParams(document.cookie.split("; ").join("&")).get(
    "user_id"
  );
  return user && user !== GUEST ? user : null;
}
