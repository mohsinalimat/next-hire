import {
  computed,
  reactive,
  ref,
  shallowReactive,
  shallowRef,
  watch,
} from "vue";
import { useCall } from "frappe-ui";
import type { DocTypeName } from "../../../constants";
import { canRead } from "../../../data/boot";

const API = "/api/v2/method/next_hire.api.dashboard.";

/** The page date range, sent to every card that reads a period. */
export type Period = { from_date: string; to_date: string };

export type Metric = { value: number | null; previous: number | null };

export type Summary = {
  applications: Metric;
  open_jobs: Metric | null;
  hires: Metric | null;
  avg_time_to_hire: Metric | null;
  offer_acceptance_rate: Metric | null;
};

export type Applications = {
  grain: "week" | "month";
  total: number;
  previous: number;
  rows: { period: string; count: number }[];
};

export type FunnelStage = { key: string; label: string; count: number };

export type ApplicantSources = {
  total: number;
  rows: { source: string | null; count: number }[];
};

export type HireSources = {
  total: number;
  /** Applicants from every source in the period. */
  applicants: number;
  /** `hires`: offers accepted in the period. `hired_applicants`: of `applicants`, those with an accepted offer. */
  rows: {
    source: string | null;
    hires: number;
    applicants: number;
    hired_applicants: number;
  }[];
};

export type HiresByDepartment = {
  total: number;
  /** At most 7 rows, by open positions. The last has `others` set when departments were grouped. */
  rows: {
    department: string | null;
    hires: number;
    open_positions: number;
    others: boolean;
  }[];
};

export type HiringPlan = {
  planned: number;
  actual: number;
  rows: { month: string; planned: number; actual: number }[];
};

export type TimeToHire = {
  avg_days: number | null;
  previous_avg_days: number | null;
  total_days: number;
  hires: number;
  rows: {
    department: string | null;
    hires: number;
    open_positions: number;
    avg_days: number | null;
  }[];
};

export type TimeToFill = {
  departments: string[];
  department: string | null;
  jobs: { name: string; title: string }[];
  rows: Record<string, string | number | null>[];
};

export type JobPipeline = {
  total: number;
  stages: string[];
  departments: string[];
  rows: {
    name: string;
    title: string;
    department: string | null;
    location: string | null;
    vacancies: number;
    applied: number;
    active: number;
    hired: number;
    stages: Record<string, number>;
  }[];
};

export type JobOpenings = {
  total: number;
  departments: string[];
  rows: {
    name: string;
    title: string;
    department: string | null;
    vacancies: number;
    filled: number;
    days_open: number;
  }[];
};

// The last answer for each endpoint and params, for the page session. In memory
// only: aggregated HR numbers are not written to the browser's storage. The oldest
// entries go once there are more than MAX_CACHED, so searches do not pile up.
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
export function fetchedAt(
  method: string,
  params: Record<string, unknown>
): number | undefined {
  return cache.get(cacheKey(method, params))?.at;
}

/**
 * Calls one dashboard endpoint, and again every time its params change.
 *
 * Stale while revalidate: params seen before show their last answer at once,
 * and a request for fresh numbers still goes out. The fresh answer replaces it
 * quietly when it comes, so a new application or hire is never hidden.
 *
 * - `pending`: no data yet. Bind it to `DataState :loading` for the skeleton.
 * - `refreshing`: new params are loading and the card still shows the answer for
 *   the old params. Bind it to `DataState :refreshing`, so the card dims instead
 *   of swapping to a skeleton of another height and moving the page. A quiet
 *   refresh of cached params does not set it.
 */
export function useDashboardCall<T>(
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
  let latest = 0;

  watch(
    () => cacheKey(method, params()),
    async (key) => {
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
        // A failed quiet refresh keeps the cached answer on screen.
        if (run !== latest || hit) return;
        error.value =
          failure instanceof Error ? failure : new Error(String(failure));
      } finally {
        if (run === latest) fetching.value = false;
      }
    },
    { immediate: true }
  );

  return reactive({
    data,
    error,
    pending: computed(() => fetching.value && data.value == null),
    refreshing: computed(() => fetching.value && data.value != null),
  });
}

/** The card shows only when the user can read every doctype it counts, like its API checks. */
export function canReadAll(...doctypes: DocTypeName[]): boolean {
  return doctypes.every(canRead);
}

export function periodFromDays(days: number): Period {
  const to = new Date();
  const from = new Date(to);
  from.setDate(to.getDate() - (days - 1));
  return { from_date: isoDate(from), to_date: isoDate(to) };
}

function isoDate(date: Date): string {
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${date.getFullYear()}-${month}-${day}`;
}
