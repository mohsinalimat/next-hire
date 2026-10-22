import { useCachedCall } from "../../../data/call";
import type { Person } from "../../../data/people";

const API = "next_hire.api.candidate.";

/** Calls one Candidate page endpoint, and again every time its params change. See `useCachedCall`. */
export function useCandidateCall<T>(
  method: string,
  params: () => Record<string, unknown>
) {
  return useCachedCall<T>(API + method, params);
}

export type Email = {
  kind: "email";
  on: string;
  by: string | null;
  sent: boolean;
  sender: string | null;
  sender_email: string | null;
  recipients: string | null;
  subject: string | null;
  text: string | null;
};

export type Candidate = {
  name: string;
  applicant_name: string;
  email_id: string | null;
  phone_number: string | null;
  country: string | null;
  designation: string | null;
  /** The Job Opening name. */
  job_title: string | null;
  status: string;
  source: string | null;
  source_name: string | null;
  employee_referral: string | null;
  /** Stars out of 5. */
  rating: number | null;
  cover_letter: string | null;
  resume_attachment: string | null;
  resume_link: string | null;
  currency: string | null;
  lower_range: number | null;
  upper_range: number | null;
  creation: string;
  modified: string;
  job: { name: string; title: string; salary_per: string | null } | null;
  owner: Person | null;
  journey: Journey;
  status_since: string;
  can_write: boolean;
  can_email: boolean;
  /** The candidate's current stage, one of `stages`. */
  stage: string | null;
  stage_since: string | null;
  /** The stages of the candidate's job, in order. Empty when the job has none. */
  stages: { stage: string; time_limit: number | null; has_email: boolean }[];
  /** Ask "Send the stage emails?" before moving to a stage with email. */
  ask_stage_emails: boolean;
  /** Skills found in the resume. */
  skills: string[];
  match: { score: number | null; providers: MatchResult[] };
};

/**
 * The candidate journey: the job's stages in order, each once. `on` is when the
 * candidate last entered the stage; null for a stage not reached. Empty when the
 * job has no stages.
 */
export type Journey = {
  name: string;
  on: string | null;
  state: "done" | "current" | "upcoming";
}[];

/** One match provider's result. See next_hire/matching.py. */
export type MatchResult = {
  provider: string;
  label: string;
  score: number;
  weight: number;
  matched?: string[];
  missing?: string[];
};

export type PanelMember = Person & { submitted: boolean };

export type Feedback = {
  name: string;
  interviewer: Person;
  result: string | null;
  rating: number | null;
  comment: string | null;
  submitted_on: string;
  skills: { skill: string; rating: number | null }[];
};

export type Interview = {
  name: string;
  title: string | null;
  date: string | null;
  from_time: string | null;
  to_time: string | null;
  status: string;
  upcoming: boolean;
  rating: number | null;
  panel: PanelMember[];
  feedback: Feedback[];
};

export type Offer = {
  name: string;
  status: string;
  offer_date: string | null;
  designation: string | null;
  submitted: boolean;
};

/** Null when the user cannot read the doctype. */
export type Interviews = {
  interviews: Interview[] | null;
  offers: Offer[] | null;
};

export type Document = {
  name: string;
  file_name: string;
  file_url: string;
  size: number;
  is_private: number;
  added_on: string;
  is_resume: boolean;
};

export type Documents = { resume_link: string | null; rows: Document[] };

export type ActivityItem =
  | { kind: "applied"; on: string; by: string }
  | { kind: "status"; on: string; by: string; from: string; to: string }
  | { kind: "note"; on: string; by: string; text: string | null }
  | Email
  | {
      kind: "interview";
      on: string;
      by: string;
      title: string | null;
      date: string | null;
      from_time: string | null;
      status: string;
    }
  | {
      kind: "feedback";
      on: string;
      by: string;
      title: string | null;
      result: string | null;
      rating: number | null;
      text: string | null;
    }
  | { kind: "offer"; on: string; by: string; status: string };

export type Activity = {
  items: ActivityItem[];
  people: Record<string, Person>;
};

export const CANDIDATE_TABS = [
  "overview",
  "documents",
  "interview",
  "evaluation",
  "activity",
] as const;
export type CandidateTab = typeof CANDIDATE_TABS[number];

/** The next interview that waits for a decision, today or later, soonest first. */
export function nextInterview(interviews: Interview[] | null | undefined) {
  return (
    [...(interviews ?? [])]
      .filter((row) => row.upcoming && row.date)
      .sort((a, b) =>
        `${a.date} ${a.from_time ?? ""}`.localeCompare(
          `${b.date} ${b.from_time ?? ""}`
        )
      )[0] ?? null
  );
}

/** "INR 30,000 – 40,000 / month", or null without an amount. */
export function expectedSalary(candidate: Candidate): string | null {
  const amounts = [candidate.lower_range, candidate.upper_range].filter(
    (value): value is number => Boolean(value)
  );
  if (!amounts.length) return null;
  const range = amounts
    .map((value) =>
      value.toLocaleString(undefined, { maximumFractionDigits: 0 })
    )
    .join(" – ");
  const period = candidate.job?.salary_per
    ? ` / ${candidate.job.salary_per.toLowerCase()}`
    : "";
  return `${candidate.currency ?? ""} ${range}${period}`.trim();
}

/** "182 KB". */
export function fileSize(bytes: number): string {
  if (!bytes) return "—";
  const units = ["B", "KB", "MB", "GB"];
  let size = bytes;
  let unit = 0;
  while (size >= 1024 && unit < units.length - 1) {
    size /= 1024;
    unit++;
  }
  return `${size.toFixed(unit && size < 10 ? 1 : 0)} ${units[unit]}`;
}

/** Plain text as HTML for a comment or an email: escaped, with line breaks kept. */
export function textToHtml(text: string): string {
  const escaped = text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
  return escaped
    .split(/\n{2,}/)
    .map((paragraph) => `<p>${paragraph.replace(/\n/g, "<br>")}</p>`)
    .join("");
}

/** Interview Feedback result colors. */
export const RESULT_THEMES: Record<string, "green" | "red" | "gray"> = {
  Cleared: "green",
  Rejected: "red",
};
