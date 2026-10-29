import { type Verdict } from "../constants";
import { plural } from "./format";

// The evaluation form of an Interview Type and its editor: the Evaluate modal of the
// Candidate page and the Setup page's Interview Types both use it.
// `next_hire/api/evaluation.py`.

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

export function countLabel(count: number): string {
  return plural(count, "question");
}
