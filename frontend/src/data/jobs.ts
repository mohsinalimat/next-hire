import { call } from "frappe-ui";
import { useCachedCall } from "./call";
import { showError } from "./notify";
import type { JobStateName } from "../constants";
import type { Person } from "./people";

const API = "next_hire.api.jobs.";

/** Calls one Jobs endpoint, and again every time its params change. See `useCachedCall`. */
export function useJobsCall<T>(
  method: string,
  params: () => Record<string, unknown> = () => ({}),
  enabled?: () => boolean
) {
  return useCachedCall<T>(API + method, params, enabled);
}

/** The candidate numbers are null when the user cannot read the doctype they count. */
export type JobRow = {
  name: string;
  title: string;
  state: JobStateName;
  department: string | null;
  location: string | null;
  work_mode: string | null;
  employment_type: string | null;
  vacancies: number;
  days_open: number;
  last_activity: string | null;
  applied: number | null;
  active: number | null;
  filled: number | null;
  /** Candidates per active status. */
  status_counts: Record<string, number> | null;
  /** Candidates who applied within the New window of Next Hire Settings. */
  new: number | null;
  interviewed: number | null;
  offered: number | null;
  priority: string | null;
  job_type: string | null;
  hiring_managers: Person[];
  team: TeamMember[];
};

export type TeamMember = Person & { role: "manager" | "panel" };

export type Jobs = {
  has_more: boolean;
  statuses: string[];
  departments: string[];
  rows: JobRow[];
};

export type JobsSummary = {
  tabs: {
    all: number;
    open: number;
    closed: number;
  };
  openings: number;
};

/** Candidates of all open jobs. Null when the user cannot read Job Applicant. */
export type CandidateTotals = {
  filled: number | null;
  active: number | null;
};

/** Where a job is: "Pune, India · Hybrid", "Remote", or the place alone. */
export function placeLabel(
  location: string | null | undefined,
  workMode: string | null | undefined
): string {
  return [location, workMode].filter(Boolean).join(" · ");
}

/** "Engineering · Pune, India · Hybrid · Full-time", from the parts that are set. */
export function jobMeta(job: JobRow, ...extra: string[]): string {
  return [
    job.department,
    placeLabel(job.location, job.work_mode),
    job.employment_type,
    ...extra,
  ]
    .filter(Boolean)
    .join(" · ");
}

/** The Job page of a Job Opening. */
/** What a delete takes with a job, and what keeps it (the Delete dialog). */
export const JOB_DELETE_NOTE =
  "A job that still has candidates, a staffing plan row or other linked records is kept: close it instead to stop applications.";

export function jobRoute(name: string) {
  return { name: "Job", params: { name } };
}

/** Opens or closes jobs. Returns the jobs changed; shows the failures as a toast. */
export async function setJobsState(
  names: string[],
  state: JobStateName
): Promise<string[]> {
  try {
    const result = await call<{
      changed: string[];
      failed: { name: string; error: string }[];
    }>(API + "set_state", { names, state });
    if (result.failed.length) {
      showError(
        result.failed.map((row) => `${row.name}: ${row.error}`).join(" "),
        `Could not change ${result.failed.length} jobs`
      );
    }
    return result.changed;
  } catch (error) {
    showError(error, "Could not change the jobs");
    return [];
  }
}
