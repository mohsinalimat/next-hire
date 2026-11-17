import { toast } from "frappe-ui";
import {
  isSessionEnded,
  SESSION_ENDED_MESSAGE,
  showSessionEnded,
} from "./session";

// The same message within this time shows once, so many cards failing together
// (for example when the site is down) do not stack up toasts.
const REPEAT_MS = 4000;
const recent = new Map<string, number>();

/**
 * Shows a failed request as an error toast. Every API error in the app goes through here.
 * A request refused because the session ended shows one "Log in" toast instead.
 */
export function showError(
  error: unknown,
  fallback = "Something went wrong"
): void {
  if (isSessionEnded(error)) {
    showSessionEnded();
    return;
  }
  const message = errorMessage(error) || fallback;
  const now = Date.now();
  if (now - (recent.get(message) ?? 0) < REPEAT_MS) return;
  recent.set(message, now);
  toast.error(message);
}

type RequestError = {
  message?: string;
  /** `call()`: the server's own messages (from `_server_messages`), which may hold HTML. */
  messages?: unknown[];
  /** `useCall`: the exception type, which its `message` starts with ("Type: text"). */
  type?: string;
};

/**
 * The message the server meant for the user:
 * "Not allowed to change Status after submission from Replied to
 * Shortlisted", not "/api/method/frappe.client.set_value UpdateAfterSubmitError".
 */
export function errorMessage(error: unknown): string {
  if (typeof error === "string") return plainText(error);
  if (!error || typeof error !== "object") return "";
  if (isSessionEnded(error)) return SESSION_ENDED_MESSAGE;
  const { message, messages, type } = error as RequestError;

  const serverMessages = (messages ?? []).filter(
    (item) => typeof item === "string" && item
  );
  if (serverMessages.length) return plainText(serverMessages.join(" "));

  if (message && type && message.startsWith(`${type}: `)) {
    return plainText(message.slice(type.length + 2));
  }
  return message ? plainText(message) : "";
}

/** Server messages carry HTML (<strong>, <br>, entities). A toast shows text. */
function plainText(html: string): string {
  const text =
    new DOMParser().parseFromString(html, "text/html").body.textContent ?? "";
  return text.replace(/\s+/g, " ").trim();
}
