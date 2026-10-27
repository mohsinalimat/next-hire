import { DocType } from "../../../constants";
import { canRead } from "../../../data/boot";
import { boot } from "../../../data/boot";
import { candidateRoute, evaluateRoute } from "../../../data/candidates";
import { interviewRoute } from "../../../data/interviews";

/**
 * Where an interview's feedback opens: the candidate's Evaluation tab, or the
 * interview on the Calendar for users who can read interviews but not candidates.
 * Feedback the user owes opens the Evaluate modal there (`evaluateRoute`).
 */
export function evaluationRoute(row: {
  name: string;
  job_applicant: string;
  date: string | null;
  interviewer?: { user: string };
}) {
  if (!canRead(DocType.JOB_APPLICANT))
    return interviewRoute(row.name, row.date);
  if (row.interviewer?.user === boot.user)
    return evaluateRoute(row.job_applicant, row.name);
  return { ...candidateRoute(row.job_applicant), query: { tab: "evaluation" } };
}
