import {
  computed,
  reactive,
  ref,
  shallowReactive,
  shallowRef,
  watch,
} from "vue";
import { useCall } from "frappe-ui";
import { errorMessage, showError } from "./notify";

export const API = "/api/v2/method/";

// The last answer for each endpoint and params, for the page session. In memory
// only: HR numbers and candidate lists are not written to the browser's storage.
// The oldest entries go once there are more than MAX_CACHED, so searches do not
// pile up.
const MAX_CACHED = 50;
const cache = shallowReactive(new Map<string, { data: unknown; at: number }>());

function cacheKey(method: string, params: Record<string, unknown>): string {
  return `${method}:${JSON.stringify(params)}`;
}

function remember(key: string, data: unknown) {
  cache.delete(key);
  cache.set(key, { data, at: Date.now() });
  if (cache.size > MAX_CACHED)
    cache.delete(cache.keys().next().value as string);
}

/** When the answer shown for these params was fetched, or undefined before the first answer. */
export function cachedAt(
  method: string,
  params: Record<string, unknown>
): number | undefined {
  return cache.get(cacheKey(method, params))?.at;
}

/**
 * Calls one whitelisted method (its dotted path), and again every time its params change.
 *
 * Stale while revalidate: params seen before show their last answer at once,
 * and a request for fresh data still goes out. The fresh answer replaces it
 * quietly when it comes, so a new application or hire is never hidden.
 *
 * - `pending`: no data yet. Bind it to `DataState :loading` for the skeleton.
 * - `refreshing`: new params are loading and the card still shows the answer for
 *   the old params. Bind it to `DataState :refreshing`, so the card dims instead
 *   of swapping to a skeleton of another height and moving the page. A quiet
 *   refresh of cached params does not set it.
 * - `reload()`: fetch the same params again quietly, for example after an action
 *   changed a row.
 * - `fetching`: a request the user waits for is running (not a quiet refresh of
 *   params already on screen). Bind it to a spinner or a button's `loading`.
 * - A failed request shows an error toast (`showError`).
 */
export function useCachedCall<T>(
  method: string,
  params: () => Record<string, unknown>
) {
  const call = useCall<T, Record<string, unknown>>({
    url: API + method,
    immediate: false,
  });
  const data = shallowRef<T | null>(null);
  const error = shallowRef<Error | null>(null);
  const fetching = ref(false);
  const version = ref(0);
  let latest = 0;

  // The source is a string: an array would be a new value on every run, so any
  // change the params read (for example another URL key) would send the request again.
  watch(
    () => `${version.value}|${cacheKey(method, params())}`,
    async (source) => {
      const key = source.slice(source.indexOf("|") + 1);
      const run = ++latest;
      const hit = cache.get(key);
      if (hit) {
        data.value = hit.data as T;
        error.value = null;
      }
      // Only a card without an answer for these params shows that it is loading.
      fetching.value = !hit;
      try {
        const answer = (await call.submit(params())) as T;
        if (run !== latest) return;
        remember(key, answer);
        data.value = answer;
        error.value = null;
      } catch (failure) {
        if (run !== latest) return;
        // Every failed request shows a toast, also a quiet refresh or "Load more".
        showError(failure, "Could not load the data");
        // A failed quiet refresh keeps the cached answer on screen.
        if (hit) return;
        // Inline errors show the server's message, the same as the toast.
        error.value = new Error(
          errorMessage(failure) || "Could not load the data"
        );
      } finally {
        if (run === latest) fetching.value = false;
      }
    },
    { immediate: true }
  );

  return reactive({
    data,
    error,
    fetching,
    pending: computed(() => fetching.value && data.value == null),
    refreshing: computed(() => fetching.value && data.value != null),
    reload: () => {
      version.value++;
    },
  });
}
