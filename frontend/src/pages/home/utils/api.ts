import { useCachedCall } from "../../../data/call";
import type { Person } from "../../../data/people";

export type { Person };

const API = "next_hire.api.home.";

export function useHomeCall<T>(
  method: string,
  params: () => Record<string, unknown> = () => ({})
) {
  return useCachedCall<T>(API + method, params);
}

export type Metric = { value: number; previous: number };

export type Summary = {
  open_jobs: { jobs: number; openings: number } | null;
  new_applicants: Metric | null;
  applicants_since_yesterday: number | null;
  interviews_today: number | null;
  interviews_this_week: Metric | null;
  offers_out: { value: number; sent: number } | null;
  hires: Metric | null;
  overdue_tasks: number | null;
};

type InterviewRow = {
  name: string;
  job_applicant: string;
  applicant_name: string;
  job_opening: string | null;
  job_title: string | null;
  interview_type: string | null;
  date: string | null;
};

export type Interviews = {
  rows: (InterviewRow & {
    status: string;
    from_time: string | null;
    to_time: string | null;
    interviewers: Person[];
  })[];
};

export type InterviewDays = { days: Record<string, number> };

export type OutOfOffice = {
  total: number;
  people: { employee: string; name: string }[];
};

export type ApplicantsToReview = {
  new: number;
  rows: {
    name: string;
    applicant_name: string;
    job_title: string | null;
    job_name: string | null;
    source: string | null;
    /** A fraction of 5 stars, 0 when not rated. */
    applicant_rating: number | null;
    creation: string;
  }[];
};

export type Tasks = {
  total: number;
  overdue: number;
  rows: {
    name: string;
    title: string;
    date: string | null;
    priority: string | null;
    reference_type: string | null;
    reference_name: string | null;
    reference_title: string | null;
  }[];
};

export type Offers = {
  waiting: number;
  rows: {
    name: string;
    job_applicant: string;
    applicant_name: string;
    designation: string | null;
    offer_date: string | null;
    days_waiting: number | null;
  }[];
  history_days: number;
  history: { accepted: number; rejected: number; waiting: number };
};

export type PendingFeedback = {
  total: number;
  overdue: number;
  avg_days_to_submit: number | null;
  rows: (InterviewRow & { interviewer: Person; days_late: number })[];
};

export type Evaluations = {
  counts: { all: number; waiting: number; ready: number };
  rows: (InterviewRow & { panel: number; submitted: number })[];
};

export type TimeOff = {
  employee: string | null;
  rows: { leave_type: string; remaining: number; total: number }[];
};
