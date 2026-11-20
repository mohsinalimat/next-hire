import { shallowRef } from "vue";
import { type DocTypeName } from "../constants";
import { SETUP_PAGES } from "./setup";

export type OpenRecord = {
  doctype: DocTypeName;
  /** Null for a new record. */
  name: string | null;
  /** The doctype ("Job Offer"), for the title and the messages. */
  label: string;
  /** The line under the title of a new record. */
  description?: string;
  /** Called after the record is saved, submitted, cancelled or deleted, with its name. */
  onChanged?: (name?: string) => void;
  /** Values a new record starts with (a Job Offer starts with its candidate). */
  defaults?: Record<string, unknown>;
  /** A field whose text titles the dialog instead of the record name (a ToDo's description). */
  titleField?: string;
};

export const openedRecord = shallowRef<OpenRecord | null>(null);

/** Opens a Setup record, a Job Offer or a ToDo in the app's record dialog. */
export function openRecord(
  doctype: DocTypeName,
  name: string | null,
  onChanged?: (name?: string) => void,
  defaults?: Record<string, unknown>,
  titleField?: string
): void {
  const page = SETUP_PAGES.find((item) => item.doctype === doctype);
  openedRecord.value = {
    doctype,
    name,
    label: doctype,
    description: page?.description,
    onChanged,
    defaults,
    titleField,
  };
}
