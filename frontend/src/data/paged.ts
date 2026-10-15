import { computed, reactive, ref, shallowRef, watch, type Ref } from "vue";
import { useCall } from "frappe-ui";
import { API, useCachedCall } from "./call";
import { showError } from "./notify";

/** An endpoint answer with one page of rows and the number of matching rows. */
export type Page = { total: number; rows: unknown[] };

/**
 * A list that loads more rows page by page, for "Load More" and "Show more".
 *
 * The first page is a `useCachedCall` (cached, refreshed when params change).
 * Each further page asks only for its own rows, with `offset`, and is appended.
 * So a list never asks the server for more than one page at a time: the
 * endpoints cap a request at 100 rows.
 *
 * Changing the params or the page length drops the extra pages and starts again.
 */
export function usePagedCall<T extends Page>(
  method: string,
  params: () => Record<string, unknown>,
  pageLength: Ref<number>
) {
  const first = useCachedCall<T>(method, () => ({
    ...params(),
    limit: pageLength.value,
    offset: 0,
  }));
  const next = useCall<T, Record<string, unknown>>({
    url: API + method,
    immediate: false,
  });

  const extra = shallowRef<T["rows"]>([]);
  let extraFetched = 0;
  // Local changes on top of the server rows, for an optimistic move: rows taken
  // out (by name) and rows put in at the top. A new answer from the server drops them.
  const removed = shallowRef(new Set<string>());
  const added = shallowRef<T["rows"]>([]);
  const loadingMore = ref(false);
  let generation = 0;

  // New params, a new page length, or a fresh first page: start again from page one.
  // Primitive sources only: a new array or object would count as a change on every run.
  watch([() => JSON.stringify(params()), pageLength, () => first.data], () => {
    generation++;
    extra.value = [];
    extraFetched = 0;
    removed.value = new Set();
    added.value = [];
    loadingMore.value = false;
  });

  const data = computed<T | null>(() => {
    if (!first.data) return null;
    const server = [...first.data.rows, ...extra.value];
    const kept = server.filter((row) => !removed.value.has(nameOf(row)));
    return {
      ...first.data,
      rows: [...added.value, ...kept],
      total:
        first.data.total - (server.length - kept.length) + added.value.length,
    };
  });

  /** Takes a row out of the list at once, for an optimistic move. Returns it, or null. */
  function take(name: string): T["rows"][number] | null {
    const row = data.value?.rows.find((item) => nameOf(item) === name);
    if (!row) return null;
    if (added.value.some((item: unknown) => nameOf(item) === name)) {
      added.value = added.value.filter(
        (item: unknown) => nameOf(item) !== name
      );
    } else {
      removed.value = new Set(removed.value).add(name);
    }
    return row;
  }

  /** Puts a row into the list at once. A row taken out earlier goes back to its place. */
  function put(row: T["rows"][number]) {
    const name = nameOf(row);
    if (removed.value.has(name)) {
      const next = new Set(removed.value);
      next.delete(name);
      removed.value = next;
      return;
    }
    added.value = [row, ...added.value];
  }

  async function loadMore() {
    const shown = data.value?.rows.length ?? 0;
    if (
      loadingMore.value ||
      first.fetching ||
      !data.value ||
      shown >= data.value.total
    )
      return;
    const run = generation;
    loadingMore.value = true;
    try {
      const page = (await next.submit({
        ...params(),
        limit: pageLength.value,
        offset: serverOffset(),
      })) as T;
      if (run !== generation) return;
      extraFetched += page.rows.length;
      const onScreen = new Set(data.value?.rows.map(nameOf));
      extra.value = [
        ...extra.value,
        ...page.rows.filter((row: unknown) => !onScreen.has(nameOf(row))),
      ];
    } catch (failure) {
      if (run === generation) showError(failure, "Could not load more rows");
    } finally {
      if (run === generation) loadingMore.value = false;
    }
  }

  /**
   * Where the next page starts on the server. Rows put in by an optimistic move
   * are not counted: the server sorts them into their own place. Rows taken out
   * are subtracted: they left this list on the server too, and the rows after
   * them moved up. This holds only once the move has saved: a page asked for
   * while a move saves can start a row off. The board does not load more while a
   * move saves.
   */
  function serverOffset(): number {
    const loaded = (first.data?.rows.length ?? 0) + extraFetched;
    return Math.max(loaded - removed.value.size, 0);
  }

  return reactive({
    data,
    error: computed(() => first.error),
    pending: computed(() => first.pending),
    refreshing: computed(() => first.refreshing),
    fetching: computed(() => first.fetching),
    loadingMore,
    /** Anything is loading: a new first page or the next one. Disable the list controls. */
    busy: computed(() => first.fetching || loadingMore.value),
    loadMore,
    reload: () => first.reload(),
    take,
    put,
  });
}

function nameOf(row: unknown): string {
  return String((row as { name?: unknown }).name ?? "");
}
