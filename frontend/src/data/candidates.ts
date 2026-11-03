import { reactive, ref } from "vue";
import { useCachedCall } from "./call";
import type { Person } from "./people";
import type { SortOption } from "./sort";
import type { StageKind } from "./status";

const API = "next_hire.api.candidates.";

/** Calls one Candidates endpoint, and again every time its params change. See `useCachedCall`. */
export function useCandidatesCall<T>(
  method: string,
  params: () => Record<string, unknown>,
  enabled?: () => boolean
) {
  return useCachedCall<T>(API + method, params, enabled);
}

export type NextStep = {
  kind: "interview" | "feedback" | "offer";
  label: string | null;
  date: string | null;
};

export type Candidate = {
  name: string;
  applicant_name: string;
  designation: string | null;
  /** The candidate's job and company now. */
  current_title: string | null;
  current_company: string | null;
  job_opening: string | null;
  job_title: string | null;
  status: string;
  source: string | null;
  /** The candidate's stage in their job's pipeline. */
  stage: string | null;
  /** What that stage is in the pipeline, for its badge color (`STAGE_THEMES`). */
  stage_kind: StageKind | null;
  /** How well the resume matches the job, 0 to 100; null when nothing could score it. */
  match_score: number | null;
  /** Days past the stage's time limit; null when in time or without a limit. */
  overdue_days: number | null;
  applied_on: string;
  last_activity: string;
  next_step: NextStep | null;
  owner: Person | null;
};

/** The line under a candidate's name: their job and company now ("Product Manager at
 * Acme"), else the designation they applied for. */
export function candidateSubtitle(
  row: Pick<Candidate, "current_title" | "current_company" | "designation">
): string | null {
  const { current_title: title, current_company: company } = row;
  if (title && company) return `${title} at ${company}`;
  return title || company || row.designation;
}

/** The color of a match score on the Candidates list and board, as on the design boards:
 * green from 80%, amber from 65%, else gray. */
export function matchTier(score: number): "green" | "amber" | "gray" {
  if (score >= 80) return "green";
  return score >= 65 ? "amber" : "gray";
}

/** A match at or above this percent shows green. */
export const GOOD_MATCH = 70;

export type Candidates = { has_more: boolean; rows: Candidate[] };

export type Stages = {
  stages: { status: string; count: number }[];
  active: number;
};

/** The job menu: at most 10 open jobs (or the search matches) and the open job count. */
export type JobOptions = {
  total: number | null;
  jobs: { name: string; title: string }[];
};

/** Sort fields of the candidate list and board, with the Desk field labels. */
export type SortValue =
  | "last_activity"
  | "applied"
  | "name"
  | "rating"
  | "match"
  | "status"
  | "stage"
  | "job";

export const SORTS: readonly SortOption<SortValue>[] = [
  { value: "last_activity", label: "Last Updated On", order: "desc" },
  { value: "applied", label: "Created On", order: "desc" },
  { value: "name", label: "Applicant Name", order: "asc" },
  { value: "rating", label: "Applicant Rating", order: "desc" },
  { value: "match", label: "Match Score", order: "desc" },
  { value: "status", label: "Status", order: "asc" },
  { value: "stage", label: "Stage", order: "asc" },
  { value: "job", label: "Job Opening", order: "asc" },
];

/** The Candidate page of a Job Applicant. */
/**
 * The list a candidate was opened from: its filters and sort (`get_candidates`'s
 * parameters), and the row's place in it. The Candidate page steps through the same
 * list with Previous and Next (`get_candidate_names`, a page at a time).
 */
export type CandidateList = { params: Record<string, unknown>; index: number };

/** The `get_candidates` parameters a list keeps in the candidate's URL (`?list=`). */
const LIST_PARAMS = [
  "job",
  "status",
  "search",
  "conditions",
  "sort",
  "order",
  "overdue",
];

export function candidateRoute(
  name: string,
  list?: CandidateList
): { name: string; params: { name: string }; query?: Record<string, string> } {
  const route = { name: "Candidate", params: { name } };
  if (!list) return route;
  const params = Object.fromEntries(
    LIST_PARAMS.filter(
      (key) => list.params[key] != null && list.params[key] !== ""
    ).map((key) => [key, list.params[key]])
  );
  return {
    ...route,
    query: { list: JSON.stringify(params), i: String(list.index) },
  };
}

/** GET a list's parameters, `start` and `limit`: a page of its candidates, names only. */
export const GET_CANDIDATE_NAMES = API + "get_candidate_names";

/** A candidate's name in a page of a list, for Previous and Next. */
export type CandidateNameRow = { name: string; applicant_name: string };

// The Candidate page's Previous and Next read the list it was opened from 20 names at a
// time (`pages/candidate/utils/neighbors.ts`). The pages are kept here, by
// "<list params>|<page number>", so any change to a candidate can drop them.
export const candidateNamePages = reactive(
  new Map<string, CandidateNameRow[]>()
);
/** Bumped each time the pages are dropped, so an open Candidate page reads its page again. */
export const candidateListsVersion = ref(0);

/** Drop every list's names: a candidate changed or a list reloaded, so the order may have. */
export function forgetCandidateLists(): void {
  candidateNamePages.clear();
  candidateListsVersion.value++;
}

/**
 * Where a panelist evaluates an interview: the candidate's Evaluation tab with the
 * Evaluate modal open (`evaluate`). The scorecard link copies it.
 */
export function evaluateRoute(applicant: string, interview: string) {
  return {
    ...candidateRoute(applicant),
    query: { tab: "evaluation", evaluate: interview },
  };
}

/** POST `names`: the stages and statuses the bulk dialogs offer for those candidates. */
export const GET_BULK_OPTIONS = API + "get_bulk_options";
/** POST `names`, `field` (status or custom_nh_stage), `value`, `send_emails`. */
export const BULK_UPDATE = API + "bulk_update";
/** POST `names`, `stage`, `scheduled_on`, `from_time`, `to_time`, `send_emails`. */
export const BULK_SCHEDULE = API + "bulk_schedule";
/** GET the rejection reasons, and with `name` and `reason` the email that candidate gets. */
export const GET_REJECTION_OPTIONS = API + "get_rejection_options";
/** POST `names`, `reason`, `send_email`: status Rejected with the reason. */
export const REJECT = API + "reject";

export type RejectionOptions = {
  reasons: { name: string; email_template: string | null }[];
  /** Next Hire Settings' rejection email, for reasons without their own. */
  default_template: string | null;
  /** The user may email candidates: the email preview and "Reject and email". */
  can_email: boolean;
  email: {
    /** The reason this preview is for. */
    reason: string;
    to: string | null;
    template: string;
    subject: string;
    message: string;
  } | null;
};
export type RejectResult = BulkResult & {
  changed: string[];
  /** Already rejected: left as they were, with no second email. */
  skipped: string[];
  emailed: number;
};

/** At most this many candidates in one bulk action (`MAX_BULK_CANDIDATES`). */
export const MAX_BULK_CANDIDATES = 200;

export type BulkOptions = {
  /** The stages of the candidates' jobs, in pipeline order. */
  stages: { stage: string; candidates: number; interview_types: string[] }[];
  statuses: string[];
  total: number;
};

/** What a bulk action did. `failed` lists each candidate it could not change, with why. */
export type BulkResult = { failed: { name: string; error: string }[] };
