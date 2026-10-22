import type { JobStateName } from "../../../constants";
import type { Person } from "../../../data/people";

/** The numbers of the summary strip. Null when the user cannot read the doctype counted. */
export type JobSummary = {
  active: number | null;
  /** Applicants within the New window of Next Hire Settings. */
  new: number | null;
  filled: number | null;
  /** Candidates with an interview that waits for a decision. */
  in_interviews: number | null;
  interviews_this_week: number | null;
  offers_out: number | null;
};

/** The job's post on the careers site of Next Hire Settings. */
export type JobCareers = {
  url: string;
  /** The query parameter of a referral link; null makes no referral links. */
  referral_parameter: string | null;
  /** The user's own active Employee, the default referrer. */
  employee: string | null;
};

export type Job = {
  name: string;
  title: string;
  job_title: string;
  state: JobStateName;
  status: string;
  priority: string | null;
  hiring_manager: Person | null;
  department: string | null;
  location: string | null;
  work_mode: string | null;
  employment_type: string | null;
  /** Public or Private, or a type the site adds. */
  job_type: string | null;
  designation: string | null;
  company: string | null;
  vacancies: number;
  planned_vacancies: number | null;
  staffing_plan: string | null;
  posted_on: string;
  closes_on: string | null;
  closed_on: string | null;
  days_open: number;
  currency: string | null;
  lower_range: number | null;
  upper_range: number | null;
  salary_per: string | null;
  /** Sanitized HTML. */
  description: string | null;
  /** The job's own short text for listings (`custom_nh_summary`). */
  short_summary: string | null;
  /** Sanitized HTML of what the job offers on top of pay. */
  benefits: string | null;
  /** The take-home assignment of the job. HTML is sanitized. */
  assignment: {
    required: boolean;
    instructions: string | null;
    link: string | null;
    days: number | null;
  };
  /** The application questions, in order. */
  application_form: { label: string; fieldtype: string; required: number }[];
  summary: JobSummary;
  /** Null when Next Hire Settings has no careers site. */
  careers: JobCareers | null;
};

export const JOB_TABS = ["candidates", "plan", "posting"] as const;
export type JobTab = typeof JOB_TABS[number];

/** "USD 15,000 – 30,000 / month", or null without a range. */
export function salaryRange(job: Job): string | null {
  if (!job.lower_range && !job.upper_range) return null;
  const amount = (value: number | null) =>
    value ? value.toLocaleString(undefined, { maximumFractionDigits: 0 }) : "";
  const range = [job.lower_range, job.upper_range]
    .filter(Boolean)
    .map(amount)
    .join(" – ");
  const period = job.salary_per ? ` / ${job.salary_per.toLowerCase()}` : "";
  return `${job.currency ?? ""} ${range}${period}`.trim();
}
