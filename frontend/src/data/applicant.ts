import { call, toast } from "frappe-ui";
import { showError } from "./notify";
import { DocType } from "../constants";
import { forgetCandidateLists } from "./candidates";

export async function setApplicantStatus(
  name: string,
  status: string
): Promise<boolean> {
  try {
    await call("frappe.client.set_value", {
      doctype: DocType.JOB_APPLICANT,
      name,
      fieldname: "status",
      value: status,
    });
    forgetCandidateLists();
    return true;
  } catch (error) {
    showError(error, `Could not set the status to ${status}`);
    return false;
  }
}

let lastSave: Promise<unknown> = Promise.resolve();
export function queuedSave<T>(run: () => Promise<T>): Promise<T> {
  const next = lastSave.then(run, run);
  lastSave = next.catch(() => undefined);
  return next;
}

/** The warning when a move wanted the stage emails but the site cannot send them. */
export const STAGE_EMAILS_SKIPPED =
  "The stage emails were not sent: no outgoing Email Account is set up.";

/**
 * Moves the candidate to another stage of their job. The server checks the stage.
 * `sendEmails` is the user's answer to "Send the stage emails?"; leave it out to let
 * Next Hire Settings decide. A stage with an Interview Type creates its Interview,
 * which a toast names.
 */
export async function setApplicantStage(
  name: string,
  stage: string,
  sendEmails?: boolean
): Promise<boolean> {
  try {
    const result = await call<{
      interview: string | null;
      emails_skipped: boolean;
    } | null>("next_hire.api.candidate.set_stage", {
      name,
      stage,
      send_emails: sendEmails == null ? undefined : sendEmails ? 1 : 0,
    });
    if (result?.interview)
      toast.success(`Interview ${result.interview} created for ${stage}`);
    if (result?.emails_skipped) toast.warning(STAGE_EMAILS_SKIPPED);
    forgetCandidateLists();
    return true;
  } catch (error) {
    showError(error, `Could not move the candidate to ${stage}`);
    return false;
  }
}
