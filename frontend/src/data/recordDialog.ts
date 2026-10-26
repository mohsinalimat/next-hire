import { shallowRef } from "vue";
import { DocType, type DocTypeName } from "../constants";
import { SETUP_PAGES } from "./setup";

// One record dialog for the whole app (`RecordDialogHost` in App.vue). A card or tab
// opens a record that has no page of its own (a Job Offer, a ToDo) in place, so HR
// stays on the page instead of going to Desk.

/** Labels of the records opened in place that are not Setup records. */
const LABELS: Partial<Record<DocTypeName, string>> = {
  [DocType.JOB_OFFER]: "Job offer",
  [DocType.TODO]: "ToDo",
};

export type OpenRecord = {
  doctype: DocTypeName;
  name: string;
  /** "Job offer", for the title and the messages. */
  label: string;
  /** Called after the record is saved, submitted, cancelled or deleted. */
  onChanged?: () => void;
};

export const openedRecord = shallowRef<OpenRecord | null>(null);

/** Opens a Setup record, a Job Offer or a ToDo in the app's record dialog. */
export function openRecord(
  doctype: DocTypeName,
  name: string,
  onChanged?: () => void
): void {
  const page = SETUP_PAGES.find((item) => item.doctype === doctype);
  openedRecord.value = {
    doctype,
    name,
    label: LABELS[doctype] ?? page?.label ?? doctype,
    onChanged,
  };
}
