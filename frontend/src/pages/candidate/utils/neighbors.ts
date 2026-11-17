import { computed, ref, watch, type Ref } from "vue";
import { getCall, refreshCount } from "../../../data/call";
import {
  candidateListsVersion,
  candidateNamePages as pages,
  forgetCandidateLists,
  GET_CANDIDATE_NAMES,
  type CandidateNameRow,
} from "../../../data/candidates";
import { showError } from "../../../data/notify";

/** A candidate of the list, and their place in it. */
export type Neighbor = CandidateNameRow & { index: number };

/** Names read per call: stepping through this many candidates makes one call. */
const PAGE = 20;
/** Pages kept for all lists together; the least recently used go first. */
const MAX_PAGES = 50;

// A Map keeps its insertion order: a page used again moves to the end, so the first
// keys are the least recently used.
function touch(key: string) {
  const rows = pages.get(key);
  if (!rows) return;
  pages.delete(key);
  pages.set(key, rows);
}
function remember(key: string, rows: CandidateNameRow[]) {
  pages.set(key, rows);
  for (const old of pages.keys()) {
    if (pages.size <= MAX_PAGES) break;
    pages.delete(old);
  }
}

// Every save calls `refreshAll`: a candidate may have moved, so the lists start again.
watch(refreshCount, forgetCandidateLists);

/**
 * Previous and Next of the Candidate page: the candidates around `name` in the list it
 * was opened from (`list`, the list's `get_candidates` params, and `index`, the row's
 * place). The list is read a page of 20 names at a time: the candidate's own page, and
 * the next or previous page only when the user asks, at a page's edge. When a candidate
 * changes, the pages are dropped and the current one is read again, so old and new
 * pages are never mixed. A candidate no longer at `index` is looked for in that page;
 * one that left the list gets the rows around their old place.
 */
export function useListNeighbors(
  list: Ref<Record<string, unknown> | null>,
  index: Ref<number>,
  name: Ref<string>
) {
  const key = computed(() => (list.value ? JSON.stringify(list.value) : null));
  const loading = ref(false);
  const current = computed(() => Math.floor(index.value / PAGE));

  function page(number: number): CandidateNameRow[] | undefined {
    return key.value ? pages.get(`${key.value}|${number}`) : undefined;
  }
  /** The row at a place: undefined while its page is not read, null past the list's ends. */
  function rowAt(place: number): CandidateNameRow | null | undefined {
    if (place < 0) return null;
    const rows = page(Math.floor(place / PAGE));
    return rows ? rows[place % PAGE] ?? null : undefined;
  }

  /** Read the pages not read yet. The current page is marked used first, so a new page
   * never pushes it out of the cache. */
  async function load(numbers: number[]) {
    const params = list.value;
    const listKey = key.value;
    if (!params || !listKey) return;
    touch(`${listKey}|${current.value}`);
    const missing = [...new Set(numbers)].filter(
      (number) => number >= 0 && !pages.has(`${listKey}|${number}`)
    );
    if (!missing.length) return;
    const version = candidateListsVersion.value;
    loading.value = true;
    try {
      const answers = await Promise.all(
        missing.map((number) =>
          getCall<CandidateNameRow[]>(GET_CANDIDATE_NAMES, {
            ...params,
            start: number * PAGE,
            limit: PAGE,
          })
        )
      );
      // The lists were dropped while these loaded: these pages may already be old.
      if (version !== candidateListsVersion.value) return;
      missing.forEach((number, at) =>
        remember(`${listKey}|${number}`, answers[at])
      );
    } catch (error) {
      showError(error, "Could not load the next candidates");
    } finally {
      loading.value = false;
    }
  }

  // Only the candidate's own page, usually read already, and again after the lists were
  // dropped. The pages before and after are read when the user asks.
  watch([key, current, candidateListsVersion], () => load([current.value]), {
    immediate: true,
  });

  /** Where the candidate is now: their place, else found in that page, else null. */
  const place = computed(() => {
    if (rowAt(index.value)?.name === name.value) return index.value;
    const found =
      page(current.value)?.findIndex((row) => row.name === name.value) ?? -1;
    return found < 0 ? null : current.value * PAGE + found;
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
      rowAt(after.value) === undefined && page(current.value)?.length === PAGE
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
