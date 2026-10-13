import { useCachedCall } from "./call";
import type { JobStateName } from "../constants";

const API = "next_hire.api.jobs.";

/** Calls one Jobs endpoint, and again every time its params change. See `useCachedCall`. */
export function useJobsCall<T>(
  method: string,
  params: () => Record<string, unknown> = () => ({})
) {
  return useCachedCall<T>(API + method, params);
}

/** The candidate numbers are null when the user cannot read the doctype they count. */
export type JobRow = {
  name: string;
  title: string;
  state: JobStateName;
  department: string | null;
  location: string | null;
  employment_type: string | null;
  vacancies: number;
  days_open: number;
  last_activity: string | null;
  applied: number | null;
  active: number | null;
  filled: number | null;
  /** Candidates per active status. */
  pipeline: Record<string, number> | null;
  new: number | null;
  interviewed: number | null;
  offered: number | null;
};

export type Jobs = {
  total: number;
  /** Active statuses in field order, for the pipeline segments. */
  statuses: string[];
  departments: string[];
  rows: JobRow[];
};

export type JobsSummary = {
  tabs: {
    all: number;
    published: number;
    not_published: number;
    closed: number;
  };
  openings: number;
  filled: number | null;
  active: number | null;
};

/** "Engineering · Pune · Full-time", from the parts that are set. */
export function jobMeta(job: JobRow, ...extra: string[]): string {
  return [job.department, job.location, job.employment_type, ...extra]
    .filter(Boolean)
    .join(" · ");
}
