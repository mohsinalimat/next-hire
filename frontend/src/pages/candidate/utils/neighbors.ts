import { computed, reactive, ref, watch, type Ref } from "vue";
import { getCall } from "../../../data/call";
import { GET_CANDIDATE_NAMES } from "../../../data/candidates";
import { showError } from "../../../data/notify";

/** A candidate of the list, and their place in it. */
export type Neighbor = { name: string; applicant_name: string; index: number };
type ListRow = Omit<Neighbor, "index">;

/** Names read per call: stepping through this many candidates makes one call. */
const PAGE = 20;

// The pages of each list read so far, by "<list params>|<page number>", kept while the app
// is open: stepping back and forth reads nothing again. The oldest pages go past MAX_PAGES.
const pages = reactive(new Map<string, ListRow[]>());
const MAX_PAGES = 50;
function remember(key: string, rows: ListRow[]) {
  pages.set(key, rows);
  // A Map keeps its insertion order, so the first keys are the oldest.
  for (const old of pages.keys()) {
    if (pages.size <= MAX_PAGES) break;
    pages.delete(old);
  }
}

/**
 * Previous and Next of the Candidate page: the candidates around `name` in the list it
 * was opened from (`list`, the list's `get_candidates` params, and `index`, the row's
 * place). The list is read a page of 20 names at a time: the candidate's own page, and
 * the next or previous page only when the user asks, at a page's edge. A candidate no
 * longer at `index` (the list changed) is looked for in that page; one that left the
 * list gets the rows around its old place.
 */
export function useListNeighbors(
  list: Ref<Record<string, unknown> | null>,
  index: Ref<number>,
  name: Ref<string>
) {
  const key = computed(() => (list.value ? JSON.stringify(list.value) : null));
  const loading = ref(false);

  function page(number: number): ListRow[] | undefined {
    return key.value ? pages.get(`${key.value}|${number}`) : undefined;
  }
  /** The row at a place: undefined while its page is not read, null past the list's ends. */
  function rowAt(place: number): ListRow | null | undefined {
    if (place < 0) return null;
    const rows = page(Math.floor(place / PAGE));
    return rows ? rows[place % PAGE] ?? null : undefined;
  }

  async function load(numbers: number[]) {
    const params = list.value;
    const listKey = key.value;
    if (!params || !listKey) return;
    const missing = [...new Set(numbers)].filter(
      (number) => number >= 0 && !pages.has(`${listKey}|${number}`)
    );
    if (!missing.length) return;
    loading.value = true;
    try {
      await Promise.all(
        missing.map(async (number) => {
          const rows = await getCall<ListRow[]>(GET_CANDIDATE_NAMES, {
            ...params,
            start: number * PAGE,
            limit: PAGE,
          });
          remember(`${listKey}|${number}`, rows);
        })
      );
    } catch (error) {
      showError(error, "Could not load the next candidates");
    } finally {
      loading.value = false;
    }
  }

  // Only the candidate's own page, usually read already. The pages before and after
  // are read when the user asks (Load next, Load previous).
  watch([key, index], () => load([Math.floor(index.value / PAGE)]), {
    immediate: true,
  });

  /** Where the candidate is now: their place, else found in that page, else null. */
  const place = computed(() => {
    if (rowAt(index.value)?.name === name.value) return index.value;
    const number = Math.floor(index.value / PAGE);
    const found =
      page(number)?.findIndex((row) => row.name === name.value) ?? -1;
    return found < 0 ? null : number * PAGE + found;
  });

  function neighbor(at: number): Neighbor | null {
    const row = rowAt(at);
    return row ? { ...row, index: at } : null;
  }
  // The places Previous and Next open.
  const before = computed(() => (place.value ?? index.value) - 1);
  const after = computed(() =>
    place.value != null ? place.value + 1 : index.value
  );
  const previous = computed(() => neighbor(before.value));
  const next = computed(() => neighbor(after.value));
  /** The next page is not read yet, and the current one is full, so there may be more. */
  const moreAfter = computed(
    () =>
      rowAt(after.value) === undefined &&
      page(Math.floor(index.value / PAGE))?.length === PAGE
  );
  /** The previous page is not read yet. */
  const moreBefore = computed(
    () => before.value >= 0 && rowAt(before.value) === undefined
  );

  return {
    previous,
    next,
    loading,
    moreAfter,
    moreBefore,
    loadNext: () => load([Math.floor(after.value / PAGE)]),
    loadPrevious: () => load([Math.floor(before.value / PAGE)]),
  };
}
