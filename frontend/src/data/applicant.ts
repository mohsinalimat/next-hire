import { call } from "frappe-ui";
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
