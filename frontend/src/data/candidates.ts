import { useCachedCall } from "./call";
import type { Person } from "./people";
import type { SortOption } from "./sort";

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
  job_opening: string | null;
  job_title: string | null;
  status: string;
  source: string | null;
  /** The candidate's stage in their job's pipeline. */
  stage: string | null;
  /** How well the resume matches the job, 0 to 100; null when nothing could score it. */
  match_score: number | null;
  /** Days past the stage's time limit; null when in time or without a limit. */
  overdue_days: number | null;
  applied_on: string;
  last_activity: string;
  next_step: NextStep | null;
  owner: Person | null;
};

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
export function candidateRoute(name: string) {
  return { name: "Candidate", params: { name } };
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
