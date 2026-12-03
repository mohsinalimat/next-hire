import { computed, reactive, type WritableComputedRef } from "vue";
import {
  useRoute,
  useRouter,
  type LocationQuery,
  type Router,
} from "vue-router";

// Page state that lives in the URL (?key=value): filters, search, sort, tabs and
// ranges. A page with its filters can then be shared, bookmarked and reloaded.
// A value equal to its default is left out, so a plain page has a plain URL.
// A URL can be edited by hand, so a value that is not allowed reads as the default.

// Writes in the same tick are merged into one `router.replace`, so two values
// that change together (for example a filter and the page it resets) both stay.
let pending: Record<string, string | undefined> | null = null;
// The query of the last `router.replace` still in progress. `router.currentRoute`
// changes only when that navigation ends, so a write before then builds on this
// one. Otherwise it would start from the old URL and put back a value just removed.
let navigating: LocationQuery | null = null;
// Values written but not yet in the URL. A read returns these until the navigation
// ends, so a value does not go back to the old one for a moment after a write.
const written = reactive(new Map<string, string | undefined>());

function write(router: Router, key: string, value: string | undefined) {
  written.set(key, value);
  const first = pending === null;
  pending = { ...(pending ?? {}), [key]: value };
  if (!first) return;
  queueMicrotask(() => {
    const query: LocationQuery = {
      ...(navigating ?? router.currentRoute.value.query),
    };
    for (const [name, next] of Object.entries(pending ?? {})) {
      if (next === undefined || next === "") delete query[name];
      else query[name] = next;
    }
    const batch = pending ?? {};
    pending = null;
    navigating = query;
    router.replace({ query }).finally(() => {
      if (navigating === query) navigating = null;
      for (const [name, next] of Object.entries(batch)) {
        if (written.get(name) === next) written.delete(name);
      }
    });
  });
}

/**
 * A string kept in the URL under `key`. With `allowed`, any other value (for
 * example a hand-edited `?range=foo`) reads as `fallback`.
 */
export function useQueryState<T extends string = string>(
  key: string,
  fallback: T | "" = "",
  allowed?: readonly T[]
): WritableComputedRef<T> {
  const route = useRoute();
  const router = useRouter();
  return computed({
    get: () => {
      const raw = written.has(key) ? written.get(key) : route.query[key];
      const value = (Array.isArray(raw) ? raw[0] : raw) || fallback;
      if (allowed && !allowed.includes(value as T)) return fallback as T;
      return value as T;
    },
    set: (value: T) =>
      write(router, key, value && value !== fallback ? value : undefined),
  });
}

/**
 * A JSON value (for example filter rows) kept in the URL under `key`. A value
 * that does not parse, or has the wrong shape, reads as `fallback`. `isValid`
 * checks the shape. Without it, the value must be the same kind as `fallback`:
 * an array for an array, an object for an object.
 */
export function useQueryJson<T>(
  key: string,
  fallback: T,
  isValid: (value: unknown) => value is T = (value): value is T =>
    sameKind(value, fallback)
): WritableComputedRef<T> {
  const text = useQueryState(key);
  const empty = JSON.stringify(fallback);
  return computed({
    get: () => {
      if (!text.value) return fallback;
      try {
        const value: unknown = JSON.parse(text.value);
        return isValid(value) ? value : fallback;
      } catch {
        // A hand-edited or cut-off link: ignore the value.
        return fallback;
      }
    },
    set: (value: T) => {
      const next = JSON.stringify(value);
      text.value = next === empty ? "" : next;
    },
  });
}

function sameKind(value: unknown, fallback: unknown): boolean {
  if (Array.isArray(fallback)) return Array.isArray(value);
  if (fallback !== null && typeof fallback === "object") {
    return value !== null && typeof value === "object" && !Array.isArray(value);
  }
  return typeof value === typeof fallback;
}
