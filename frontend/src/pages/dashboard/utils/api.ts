import { cachedAt, useCachedCall } from "../../../data/call";
import { isoDate } from "../../../data/format";

const API = "next_hire.api.dashboard.";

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

export function useDashboardCall<T>(
  method: string,
  params: () => Record<string, unknown>
) {
  return useCachedCall<T>(API + method, params);
}

export function fetchedAt(
  method: string,
  params: Record<string, unknown>
): number | undefined {
  return cachedAt(API + method, params);
}

export function periodFromDays(days: number): Period {
  const to = new Date();
  const from = new Date(to);
  from.setDate(to.getDate() - (days - 1));
  return { from_date: isoDate(from), to_date: isoDate(to) };
}
