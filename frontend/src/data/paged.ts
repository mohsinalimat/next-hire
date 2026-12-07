import {
  computed,
  reactive,
  ref,
  shallowRef,
  watch,
  type Ref,
  type WritableComputedRef,
} from "vue";
import { useCall } from "frappe-ui";
import { API, useCachedCall, queryParams } from "./call";
import { showError } from "./notify";
import { useQueryState } from "./query";

/** The page sizes of the list footer, as in the Desk list view. */
export const PAGE_LENGTHS = [20, 100, 500, 2500] as const;

export function usePageLength(): WritableComputedRef<number> {
  const text = useQueryState(
    "rows",
    String(PAGE_LENGTHS[0]),
    PAGE_LENGTHS.map(String)
  );
  return computed({
    get: () => Number(text.value),
    set: (length: number) => (text.value = String(length)),
  });
}

// The rows each list loaded past its first page, for this page load. A list opened
// again (back from a record it links to) shows them at once, under its cached first
// page, and reads them again, a page at a time. The oldest go after MAX_REMEMBERED.
const MAX_REMEMBERED = 20;
const remembered = new Map<
  string,
  { rows: unknown[]; fetched: number; hasMore: boolean | null }
>();

/**
 * An endpoint answer with one page of rows. A long list says whether more rows
 * follow (`has_more`), and its count is a separate call (`useListCount`). A short
 * list, such as a master of a few dozen records, can send its `total` instead.
 */
export type Page = {
  rows: unknown[];
  has_more?: boolean;
  total?: number | null;
};

/** The answer of a count endpoint (`list_count` in utils.py). */
export type ListCount = {
  /** Null when an exact count took too long. */
  count: number | null;
  /** True when there are more rows than `count`: the count stopped at 1000. */
  more: boolean;
};

/**
 * A list that loads more rows page by page, for "Load More" and "Show more".
 *
 * The first page is a `useCachedCall` (cached, refreshed when params change).
 * Each further page asks only for its own rows, with `offset`, and is appended.
 * So a list never asks the server for more than one page at a time: the
 * endpoints cap a request at 100 rows (2500 for the Jobs and Candidates lists).
 *
 * `hasMore` says whether another page follows: from the last page's `has_more`,
 * or from `total` for a list that sends it.
 *
 * Changing the params or the page length drops the extra pages and starts again.
 * A list opened again with the same params and page length gets back the pages it
 * had loaded (see `remembered`).
 */
export function usePagedCall<T extends Page>(
  method: string,
  params: () => Record<string, unknown>,
  pageLength: Ref<number>,
  /** What tells two rows apart: their `name`, unless several rows share one. */
  keyOf: (row: unknown) => string = nameOf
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
  // `has_more` of the last page loaded with Load More. Null before the first.
  const lastHasMore = ref<boolean | null>(null);
  // Local changes on top of the server rows, for an optimistic move: rows taken
  // out (by name) and rows put in at the top. A new answer from the server drops them.
  const removed = shallowRef(new Set<string>());
  const added = shallowRef<T["rows"]>([]);
  const loadingMore = ref(false);
  let generation = 0;

  const keyFor = (paramsText: string, length: number) =>
    `${method}:${paramsText}:${length}`;
  const memoryKey = () => keyFor(JSON.stringify(params()), pageLength.value);
  function remember() {
    const key = memoryKey();
    remembered.delete(key);
    remembered.set(key, {
      rows: extra.value,
      fetched: extraFetched,
      hasMore: lastHasMore.value,
    });
    if (remembered.size > MAX_REMEMBERED)
      remembered.delete(remembered.keys().next().value as string);
  }
  // Back on a list: its cached first page is on screen, so the pages loaded under it
  // show too, until the fresh first page comes and they are read again.
  const saved = first.data ? remembered.get(memoryKey()) : undefined;
  let restoring = Boolean(saved?.fetched);
  if (saved) {
    extra.value = saved.rows;
    extraFetched = saved.fetched;
    lastHasMore.value = saved.hasMore;
  }

  function startAgain() {
    generation++;
    restoring = false;
    remembered.delete(memoryKey());
    extra.value = [];
    extraFetched = 0;
    lastHasMore.value = null;
    removed.value = new Set();
    added.value = [];
    loadingMore.value = false;
  }
  // New params or a new page length: start again from page one, and forget the pages
  // loaded for the old ones, which are no longer on screen. Primitive sources only: a
  // new array or object would count as a change on every run.
  watch(
    [() => JSON.stringify(params()), pageLength],
    (_now, [oldParams, oldLength]) => {
      remembered.delete(keyFor(oldParams, oldLength));
      startAgain();
    }
  );
  // A fresh first page starts again too, except on a list opened again: the pages it
  // had loaded are read again instead.
  watch(
    () => first.data,
    () => (restoring ? readAgain() : startAgain())
  );

  /**
   * Reads the rows loaded past the first page again, a page length at a time: the
   * endpoints cap one request, so one call for all of them would drop rows. The
   * remembered rows stay on screen until every page is in.
   */
  async function readAgain() {
    restoring = false;
    const run = ++generation;
    const start = first.data?.rows.length ?? 0;
    loadingMore.value = true;
    try {
      const rows: unknown[] = [];
      let hasMore: boolean | null = null;
      while (rows.length < extraFetched) {
        const limit = Math.min(pageLength.value, extraFetched - rows.length);
        const page = (await next.submit(
          queryParams({ ...params(), limit, offset: start + rows.length })
        )) as T;
        if (run !== generation) return;
        rows.push(...page.rows);
        hasMore = page.has_more ?? null;
        if (page.rows.length < limit || hasMore === false) break;
      }
      extraFetched = rows.length;
      lastHasMore.value = hasMore;
      const onFirst = new Set(first.data?.rows.map(keyOf));
      extra.value = rows.filter((row: unknown) => !onFirst.has(keyOf(row)));
      remember();
    } catch (failure) {
      if (run === generation) showError(failure, "Could not load more rows");
    } finally {
      if (run === generation) loadingMore.value = false;
    }
  }

  const data = computed<T | null>(() => {
    if (!first.data) return null;
    const server = [...first.data.rows, ...extra.value];
    const kept = server.filter((row) => !removed.value.has(keyOf(row)));
    const answer = { ...first.data, rows: [...added.value, ...kept] };
    if (first.data.total != null) {
      answer.total =
        first.data.total - (server.length - kept.length) + added.value.length;
    }
    return answer;
  });

  const hasMore = computed(() => {
    if (!data.value) return false;
    if (first.data?.has_more !== undefined)
      return lastHasMore.value ?? first.data.has_more;
    return data.value.rows.length < (data.value.total ?? 0);
  });

  /** Takes a row out of the list at once, for an optimistic move. Returns it, or null. */
  function take(name: string): T["rows"][number] | null {
    const row = data.value?.rows.find((item) => keyOf(item) === name);
    if (!row) return null;
    if (added.value.some((item: unknown) => keyOf(item) === name)) {
      added.value = added.value.filter((item: unknown) => keyOf(item) !== name);
    } else {
      removed.value = new Set(removed.value).add(name);
    }
    return row;
  }

  /** Puts a row into the list at once. A row taken out earlier goes back to its place. */
  function put(row: T["rows"][number]) {
    const name = keyOf(row);
    if (removed.value.has(name)) {
      const next = new Set(removed.value);
      next.delete(name);
      removed.value = next;
      return;
    }
    added.value = [row, ...added.value];
  }

  /** Loads the next page. Resolves to false when the request failed. */
  async function loadMore(): Promise<boolean> {
    if (loadingMore.value || first.fetching || !hasMore.value) return true;
    const run = generation;
    loadingMore.value = true;
    try {
      const page = (await next.submit(
        queryParams({
          ...params(),
          limit: pageLength.value,
          offset: serverOffset(),
        })
      )) as T;
      if (run !== generation) return true;
      extraFetched += page.rows.length;
      if (page.has_more !== undefined) lastHasMore.value = page.has_more;
      const onScreen = new Set(data.value?.rows.map(keyOf));
      extra.value = [
        ...extra.value,
        ...page.rows.filter((row: unknown) => !onScreen.has(keyOf(row))),
      ];
      remember();
      return true;
    } catch (failure) {
      if (run !== generation) return true;
      showError(failure, "Could not load more rows");
      return false;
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
    hasMore,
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

/**
 * The count under a long list, from its own endpoint, so the rows never wait for it.
 *
 * It is sent only when `ready` is true: pass the list's `hasMore` and `fetching`,
 * so the count goes after the rows have loaded, and never for a list that fits on
 * one page (its rows are the count). The server stops counting at 1000 and the
 * footer shows "1000+"; `countAll()` asks for the exact count of the same filters.
 */
export function useListCount(
  method: string,
  params: () => Record<string, unknown>,
  ready: () => boolean
) {
  // The filters the user asked an exact count for. Other filters count to 1000 again.
  const exactFor = ref<string | null>(null);
  const key = () => JSON.stringify(params());
  const call = useCachedCall<ListCount>(
    method,
    () => ({ ...params(), exact: exactFor.value === key() ? 1 : undefined }),
    ready
  );
  return reactive({
    count: computed(() => call.data?.count ?? null),
    more: computed(() => call.data?.more ?? false),
    loading: computed(() => call.fetching),
    countAll: () => (exactFor.value = key()),
    reload: () => call.reload(),
  });
}

function nameOf(row: unknown): string {
  return String((row as { name?: unknown }).name ?? "");
}
