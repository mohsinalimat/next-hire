/**
 * Copies text to the clipboard. Falls back to a hidden text selection where the
 * Clipboard API is missing (a plain-http site) or refuses (the page lost focus).
 * Returns whether it copied.
 */
export async function copyText(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return copyBySelection(text);
  }
}

function copyBySelection(value: string): boolean {
  const area = document.createElement("textarea");
  area.value = value;
  area.setAttribute("readonly", "");
  area.style.position = "fixed";
  area.style.opacity = "0";
  // Inside a dialog, focus may only move within it.
  (
    document.activeElement?.closest("[role=dialog]") ?? document.body
  ).appendChild(area);
  area.select();
  try {
    return document.execCommand("copy");
  } catch {
    return false;
  } finally {
    area.remove();
  }
}
