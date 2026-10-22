import { call, toast } from "frappe-ui";
import { showError } from "./notify";
import { DocType } from "../constants";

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
    return true;
  } catch (error) {
    showError(error, `Could not set the status to ${status}`);
    return false;
  }
}

/** Applicant Rating as stars out of 5, from the stored fraction. Null when not rated. */
export function ratingStars(
  fraction: number | null | undefined
): number | null {
  return fraction ? Math.round(fraction * 50) / 10 : null;
}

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
    const result = await call<{ interview: string | null } | null>(
      "next_hire.api.candidate.set_stage",
      {
        name,
        stage,
        send_emails: sendEmails == null ? undefined : sendEmails ? 1 : 0,
      }
    );
    if (result?.interview)
      toast.success(`Interview ${result.interview} created for ${stage}`);
    return true;
  } catch (error) {
    showError(error, `Could not move the candidate to ${stage}`);
    return false;
  }
}
