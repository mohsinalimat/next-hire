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
  /** Null for a new record. */
  name: string | null;
  /** "Job offer", for the title and the messages. */
  label: string;
  /** The line under the title of a new record. */
  description?: string;
  /** Called after the record is saved, submitted, cancelled or deleted, with its name. */
  onChanged?: (name?: string) => void;
};

export const openedRecord = shallowRef<OpenRecord | null>(null);

/** Opens a Setup record, a Job Offer or a ToDo in the app's record dialog. */
export function openRecord(
  doctype: DocTypeName,
  name: string | null,
  onChanged?: (name?: string) => void
): void {
  const page = SETUP_PAGES.find((item) => item.doctype === doctype);
  openedRecord.value = {
    doctype,
    name,
    label: LABELS[doctype] ?? page?.label ?? doctype,
    description: page?.description,
    onChanged,
  };
}
