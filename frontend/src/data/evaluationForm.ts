import { type Verdict } from "../constants";
import { plural } from "./format";

export const EVALUATION_API = "next_hire.api.evaluation.";

/** Minutes a panelist needs per question, for "about 6 min for panelists". */
const MINUTES_PER_QUESTION = 0.6;

export type FormQuestion = { question: string };

export type FormSkill = {
  skill: string;
  description: string | null;
  questions: FormQuestion[];
};

export type EvaluationForm = {
  name: string;
  skills: FormSkill[];
  can_edit: boolean;
  can_add_questions: boolean;
};

export type LibrarySkill = {
  skill: string;
  description: string | null;
  questions: number;
};

export type LibraryQuestion = { question: string; used_in: number };

export type Answer = {
  skill: string;
  question: string | null;
  asked: boolean;
  verdict: Verdict | null;
  note: string;
};

export function panelMinutes(count: number): string {
  return `about ${Math.max(1, Math.round(count * MINUTES_PER_QUESTION))} min`;
}

export function formItems(form: Pick<EvaluationForm, "skills">): Answer[] {
  return form.skills.flatMap<Answer>((section) =>
    section.questions.length
      ? section.questions.map((row) => ({
          skill: section.skill,
          question: row.question,
          asked: false,
          verdict: null,
          note: "",
        }))
      : [
          {
            skill: section.skill,
            question: null,
            asked: false,
            verdict: null,
            note: "",
          },
        ]
  );
}

export function countLabel(count: number): string {
  return plural(count, "question");
}
