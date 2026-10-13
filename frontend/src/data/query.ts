import { computed, type WritableComputedRef } from "vue";
import {
  useRoute,
  useRouter,
  type LocationQuery,
  type Router,
} from "vue-router";

// Page state that lives in the URL (?key=value): filters, search, sort, tabs and
// ranges. A page with its filters can then be shared, bookmarked and reloaded.
// A value equal to its default is left out, so a plain page has a plain URL.

// Writes in the same tick are merged into one `router.replace`, so two values
// that change together (for example a filter and the page it resets) both stay.
let pending: Record<string, string | undefined> | null = null;
// The query of the last `router.replace` still in progress. `router.currentRoute`
// changes only when that navigation ends, so a write before then builds on this
// one. Otherwise it would start from the old URL and put back a value just removed.
let navigating: LocationQuery | null = null;

function write(router: Router, key: string, value: string | undefined) {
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
    pending = null;
    navigating = query;
    router.replace({ query }).finally(() => {
      if (navigating === query) navigating = null;
    });
  });
}

/** A string kept in the URL under `key`. */
export function useQueryState<T extends string = string>(
  key: string,
  fallback: T | "" = ""
): WritableComputedRef<T> {
  const route = useRoute();
  const router = useRouter();
  return computed({
    get: () => {
      const value = route.query[key];
      return ((Array.isArray(value) ? value[0] : value) || fallback) as T;
    },
    set: (value: T) =>
      write(router, key, value && value !== fallback ? value : undefined),
  });
}

/** A JSON value (for example filter rows) kept in the URL under `key`. */
export function useQueryJson<T>(
  key: string,
  fallback: T
): WritableComputedRef<T> {
  const text = useQueryState(key);
  const empty = JSON.stringify(fallback);
  return computed({
    get: () => {
      if (!text.value) return fallback;
      try {
        return JSON.parse(text.value) as T;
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
