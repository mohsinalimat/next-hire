import { computed, ref, type Ref } from "vue";
import { useQueryJson } from "./query";

// Resized column widths, kept in this browser per table (`storage-key`). One shared
// ref per key, so a saved layout can read and set the widths a table shows.
const PREFIX = "next-hire:column-widths:v2:";
const stores = new Map<string, Ref<Record<string, string>>>();

function read(key: string): Record<string, string> {
  try {
    return JSON.parse(window.localStorage.getItem(PREFIX + key) || "{}");
  } catch {
    return {};
  }
}

export function columnWidths(key: string): Ref<Record<string, string>> {
  let store = stores.get(key);
  if (!store) {
    store = ref(read(key));
    stores.set(key, store);
  }
  return store;
}

export function saveColumnWidths(key: string, widths?: Record<string, string>) {
  const store = columnWidths(key);
  if (widths) store.value = widths;
  try {
    window.localStorage.setItem(PREFIX + key, JSON.stringify(store.value));
  } catch {
    // Private windows can block storage. The widths still apply for this visit.
  }
}

const isKeys = (value: unknown): value is string[] =>
  Array.isArray(value) && value.every((item) => typeof item === "string");

/**
 * The columns a list shows, in order, kept in the URL as `columns` (a JSON list of
 * keys). No `columns` shows every column in its default order. `fixed` columns
 * always show; a key the table does not have is dropped.
 */
export function useColumnKeys(
  all: readonly string[],
  fixed: readonly string[] = []
) {
  const saved = useQueryJson<string[]>("columns", [], isKeys);
  return computed<string[]>({
    get: () => {
      const keys = saved.value.filter((key) => all.includes(key));
      if (!keys.length) return [...all];
      const missing = fixed.filter((key) => !keys.includes(key));
      return [...missing, ...keys];
    },
    set: (keys) => {
      const next = keys.filter((key) => all.includes(key));
      saved.value = next.join() === all.join() ? [] : next;
    },
  });
}
