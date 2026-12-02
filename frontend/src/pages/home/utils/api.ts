import { call, toast } from "frappe-ui";
import { useCachedCall } from "../../../data/call";
import { showError } from "../../../data/notify";
import type { Person } from "../../../data/people";

export type { Person };

export const API = "next_hire.api.home.";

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
    /** The job's stage that uses the Interview Type, for the bar color the Calendar uses too. */
    round: string | null;
    from_time: string | null;
    to_time: string | null;
    /** `accepted`: accepted the calendar invite of the interview. */
    interviewers: (Person & { accepted: boolean })[];
  })[];
};

export type OutOfOffice = {
  total: number;
  people: { employee: string; name: string; image: string | null }[];
};

export type ApplicantsToReview = {
  new: number;
  rows: {
    name: string;
    applicant_name: string;
    job_title: string | null;
    job_name: string | null;
    source: string | null;
    /** 0 to 100, null when no match provider could score the candidate. */
    match_score: number | null;
    /** Applied within the New window of Next Hire Settings. */
    is_new: boolean;
    creation: string;
  }[];
};
export const TASKS_PAGE = 5;
export const MAX_TASKS = 50;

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
  /** A Job Offer Reminder Template is set in Next Hire Settings. */
  can_nudge: boolean;
  rows: {
    name: string;
    job_applicant: string;
    applicant_name: string;
    designation: string | null;
    offer_date: string | null;
    days_waiting: number | null;
    /** Days until the offer expires (negative once expired). Null without an expiry setting. */
    expires_in: number | null;
  }[];
  history_days: number;
  history: { accepted: number; rejected: number; waiting: number };
};

export type PendingFeedback = {
  total: number;
  /** The feedback reminder template is set in HR Settings. */
  can_remind: boolean;
  overdue: number;
  avg_days_to_submit: number | null;
  rows: (InterviewRow & { interviewer: Person; days_late: number })[];
};

export type Evaluations = {
  rows: (InterviewRow & { panel: number; submitted: number })[];
  has_more: boolean;
  /** How many there are in all: on the first page only. */
  total: number | null;
};

export type TimeOff = {
  employee: string | null;
  rows: { leave_type: string; remaining: number; total: number }[];
};

/** Sends a reminder email. Returns true when it was sent; shows the error otherwise. */
export async function sendReminder(
  method: "nudge_offer" | "remind_feedback",
  params: Record<string, string>
): Promise<boolean> {
  try {
    await call(API + method, params);
    toast.success("Reminder sent");
    return true;
  } catch (error) {
    showError(error, "Could not send the reminder");
    return false;
  }
}
