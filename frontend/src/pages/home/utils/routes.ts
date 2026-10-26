import { DocType } from "../../../constants";
import { canRead } from "../../../data/boot";
import { candidateRoute } from "../../../data/candidates";
import { interviewRoute } from "../../../data/interviews";

/**
 * Where an interview's feedback opens: the candidate's Evaluation tab, or the
 * interview on the Calendar for users who can read interviews but not candidates.
 */
export function evaluationRoute(row: {
  name: string;
  job_applicant: string;
  date: string | null;
}) {
  return canRead(DocType.JOB_APPLICANT)
    ? { ...candidateRoute(row.job_applicant), query: { tab: "evaluation" } }
    : interviewRoute(row.name, row.date);
}
