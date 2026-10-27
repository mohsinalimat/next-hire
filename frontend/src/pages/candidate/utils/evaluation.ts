import { call } from "frappe-ui";
import {
  InterviewStatus,
  NEGATIVE_VERDICTS,
  VERDICT_POINTS,
  VERDICTS,
  type Verdict,
} from "../../../constants";
import { plural } from "../../../data/format";
import type { Feedback } from "./api";

/** `next_hire/api/evaluation.py`. */
export const EVALUATION_API = "next_hire.api.evaluation.";

/** Minutes a panelist needs per question, for "about 6 min for panelists". */
const MINUTES_PER_QUESTION = 0.6;

/** One question of a form. Its name is the question text (Interview Question). */
export type FormQuestion = { question: string };

export type FormSkill = {
  skill: string;
  description: string | null;
  questions: FormQuestion[];
};

/** The evaluation form of an Interview Type (`get_form`). */
export type EvaluationForm = {
  name: string;
  skills: FormSkill[];
  /** Ask for a note on a No or Strong no answer. */
  note_on_no: boolean;
  can_edit: boolean;
  can_add_questions: boolean;
};

/** A skill card of the form editor (`get_skills`). */
export type LibrarySkill = {
  skill: string;
  description: string | null;
  /** Library questions of the skill. */
  questions: number;
};

/** A library question (`get_questions`), with the Interview Types that ask it. */
export type LibraryQuestion = { question: string; used_in: number };

/** One answer: a question's verdict, or a skill's when it has no questions. */
export type Answer = {
  skill: string;
  question: string | null;
  verdict: Verdict | null;
  note: string;
};

/** An interview waiting for the user's evaluation, for the candidate menu. */
export type QueueItem = {
  interview: string;
  applicant: string;
  applicant_name: string;
  round: string | null;
  submitted: boolean;
  days_late: number;
  ended: boolean;
};

/** What the Evaluate modal loads for one interview (`get_evaluation`). */
export type Evaluation = {
  interview: {
    name: string;
    interview_type: string;
    round: string | null;
    applicant: string;
    applicant_name: string;
    job_title: string | null;
    date: string | null;
    status: string;
  };
  form: EvaluationForm;
  /** The user's submitted evaluation, to edit it. */
  mine: {
    name: string;
    recommendation: Verdict | null;
    comment: string;
    answers: {
      question: string | null;
      skill: string;
      verdict: Verdict;
      note: string | null;
    }[];
    score: number | null;
  } | null;
  /** Why the user cannot submit, or null. */
  blocker: string | null;
  queue: QueueItem[];
};

/** Badge colors of the verdicts. */
export const VERDICT_THEMES: Record<Verdict, "red" | "amber" | "green"> = {
  "Strong no": "red",
  No: "amber",
  Yes: "green",
  "Strong yes": "green",
};

/** Fills of the verdicts in the recommendation bar, worst to best. */
export const VERDICT_FILLS: Record<Verdict, string> = {
  "Strong no": "bg-surface-red-7",
  No: "bg-surface-orange-6",
  Yes: "bg-surface-green-6",
  "Strong yes": "bg-surface-green-7",
};

/** The verdict pickers' options, worst to best. */
export const VERDICT_OPTIONS = VERDICTS.map((verdict) => ({
  label: verdict,
  value: verdict,
}));

export function isVerdict(value: unknown): value is Verdict {
  return VERDICTS.includes(value as Verdict);
}

/**
 * A feedback's verdict: the form's recommendation, else the stock result of feedback
 * given in Desk (Cleared as Yes, Rejected as No).
 */
export function verdictOf(
  feedback: Pick<Feedback, "recommendation" | "result">
): Verdict | null {
  if (feedback.recommendation) return feedback.recommendation;
  if (feedback.result === InterviewStatus.CLEARED) return "Yes";
  if (feedback.result === InterviewStatus.REJECTED) return "No";
  return null;
}

export function isYes(verdict: Verdict): boolean {
  return VERDICT_POINTS[verdict] > 3;
}

/** The score out of 5: the average points of the answers and the recommendation. */
export function evaluationScore(
  answers: { verdict: Verdict | null }[],
  recommendation: Verdict | null
): number | null {
  const points = [...answers.map((row) => row.verdict), recommendation]
    .filter(isVerdict)
    .map((verdict) => VERDICT_POINTS[verdict]);
  if (!points.length) return null;
  return (
    Math.round(
      (points.reduce((sum, value) => sum + value, 0) / points.length) * 10
    ) / 10
  );
}

/** "about 6 min" for a form of `count` questions. */
export function panelMinutes(count: number): string {
  return `about ${Math.max(1, Math.round(count * MINUTES_PER_QUESTION))} min`;
}

/** The questions a form asks: its questions, or one per skill without questions. */
export function formItems(form: Pick<EvaluationForm, "skills">): Answer[] {
  return form.skills.flatMap<Answer>((section) =>
    section.questions.length
      ? section.questions.map((row) => ({
          skill: section.skill,
          question: row.question,
          verdict: null,
          note: "",
        }))
      : [{ skill: section.skill, question: null, verdict: null, note: "" }]
  );
}

/**
 * "All say yes", "1 yes, 1 no, 1 pending": the panel's verdicts on one interview.
 * Null before anyone answered and with no one pending.
 */
export function verdictSummary(
  verdicts: (Verdict | null)[],
  pending: number
): string | null {
  const yes = verdicts.filter((verdict) => verdict && isYes(verdict)).length;
  const no = verdicts.filter((verdict) => verdict && !isYes(verdict)).length;
  if (!yes && !no) return pending ? `${pending} pending` : null;
  if (!pending && !no) return "All say yes";
  if (!pending && !yes) return "All say no";
  return [
    yes && `${yes} yes`,
    no && `${no} no`,
    pending && `${pending} pending`,
  ]
    .filter(Boolean)
    .join(", ");
}

/** The tone of a verdict summary: green when all said yes, red when all said no. */
export function summaryTone(
  verdicts: (Verdict | null)[]
): "green" | "red" | "amber" | "gray" {
  const given = verdicts.filter(isVerdict);
  if (!given.length) return "gray";
  if (given.every(isYes)) return "green";
  if (!given.some(isYes)) return "red";
  return "amber";
}

export function countLabel(count: number): string {
  return plural(count, "question");
}

/** Email the panel member the HRMS feedback reminder (`home.remind_feedback`). */
export function remindFeedback(interview: string, interviewer: string) {
  return call("next_hire.api.home.remind_feedback", { interview, interviewer });
}

/** The answer is a No or Strong no on a form that asks for a note on those. */
export function noteRequired(answer: Answer, noteOnNo: boolean): boolean {
  return (
    noteOnNo &&
    Boolean(answer.verdict && NEGATIVE_VERDICTS.includes(answer.verdict))
  );
}

/** An answer is complete with a verdict, and a note when the form asks for one. */
export function answerComplete(answer: Answer, noteOnNo: boolean): boolean {
  return (
    Boolean(answer.verdict) &&
    !(noteRequired(answer, noteOnNo) && !answer.note.trim())
  );
}
