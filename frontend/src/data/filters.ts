import { computed, ref, watch, type Ref, type WritableComputedRef } from "vue";
import { useCachedCall } from "./call";
import { useQueryJson } from "./query";

/** One row of the Filter menu. A row without a value is a draft and is not sent. */
export type FilterRow = { field: string; operator: string; value: string };

export type FilterOption = { label: string; value: string };

/** A field the Filter menu offers. */
export type FilterField = {
  key: string;
  label: string;
  operators: FilterOption[];
  /**
   * The value control. The operator can override it: "is" picks set or not set,
   * "timespan" a period, "between" a date range, "in" and "not in" several values,
   * and the tree operators one record. A "link" field searches `doctype`. A
   * "datetime" field picks a date and a time, as Desk does.
   */
  control:
    | "text"
    | "number"
    | "select"
    | "combobox"
    | "link"
    | "date"
    | "datetime";
  options?: FilterOption[];
  /** The doctype a "link" field searches. */
  doctype?: string;
  /** A "link" field's label for its value, such as a job's title for its name. */
  valueLabel?: (value: string) => string | undefined;
  loading?: boolean;
  placeholder?: string;
  /** The field can be added once, for example search or job. */
  single?: boolean;
};

/**
 * A filter that the page also shows as its own control, such as the search box or
 * the job picker. The Filter menu lists it as a row, so one place shows and clears
 * every filter.
 */
export type ToolbarFilter = { value: Ref<string>; operator: string };

/**
 * All the Filter menu rows of a page: the toolbar filters that have a value, in the
 * place the menu last put them (else first), and the menu's own rows (`conditions`).
 * Writing the rows back sets the toolbar filters from their rows and keeps the rest
 * in `conditions`. A toolbar field row still without a value stays in `conditions`
 * as a draft until it gets one.
 */
export function useFilterRows(
  toolbar: Record<string, ToolbarFilter>,
  conditions: Ref<FilterRow[]>
): WritableComputedRef<FilterRow[]> {
  // The rows as last written by the menu. A toolbar row goes back to its place in
  // them, so the row being typed in does not jump to the top.
  let last: FilterRow[] = [];
  return computed({
    get: () => {
      const rows = [...conditions.value];
      Object.entries(toolbar)
        .filter(([, filter]) => filter.value.value)
        .map(([field, filter]) => ({
          row: { field, operator: filter.operator, value: filter.value.value },
          at: last.findIndex((row) => row.field === field),
        }))
        .sort((a, b) => a.at - b.at)
        .forEach(({ row, at }) => rows.splice(Math.max(at, 0), 0, row));
      return rows;
    },
    set: (rows) => {
      last = rows;
      for (const [field, filter] of Object.entries(toolbar)) {
        filter.value.value =
          rows.find((row) => row.field === field && row.value)?.value ?? "";
      }
      conditions.value = rows.filter(
        (row) => !(row.field in toolbar && row.value)
      );
    },
  });
}

/** The value of the "is" operator, as Desk labels it. */
export const IS_OPTIONS: FilterOption[] = [
  { label: "Set", value: "set" },
  { label: "Not Set", value: "not set" },
];

/** The values of the "timespan" operator, in Desk's order and words. */
export const TIMESPAN_OPTIONS: FilterOption[] = [
  "last 7 days",
  "last 14 days",
  "last 30 days",
  "last 90 days",
  "last week",
  "last month",
  "last quarter",
  "last 6 months",
  "last year",
  "yesterday",
  "today",
  "tomorrow",
  "this week",
  "this month",
  "this quarter",
  "this year",
  "next 7 days",
  "next 14 days",
  "next 30 days",
  "next week",
  "next month",
  "next quarter",
  "next 6 months",
  "next year",
].map((value) => ({
  value,
  label: value.replace(/(^|\s)\S/g, (letter) => letter.toUpperCase()),
}));

/** Operators whose value is a list, sent as "a,b,c". */
export const LIST_OPERATORS = ["in", "not in"];
/** Operators on a Link to a tree doctype. */
export const TREE_OPERATORS = [
  "descendants of",
  "descendants of (inclusive)",
  "not descendants of",
  "ancestors of",
  "not ancestors of",
];

/** Desk's condition labels (`frappe/public/js/frappe/ui/filters/filter.js`). */
const OPERATOR_LABELS: Record<string, string> = {
  "=": "Equals",
  "!=": "Not Equals",
  like: "Like",
  "not like": "Not Like",
  in: "In",
  "not in": "Not In",
  is: "Is",
  ">": "Greater Than",
  "<": "Less Than",
  ">=": "Greater Than Or Equal To",
  "<=": "Less Than Or Equal To",
  between: "Between",
  timespan: "Timespan",
  "descendants of": "Descendants Of",
  "descendants of (inclusive)": "Descendants Of (inclusive)",
  "not descendants of": "Not Descendants Of",
  "ancestors of": "Ancestors Of",
  "not ancestors of": "Not Ancestors Of",
};
// Date and Datetime fields read before and after, as in Desk.
const DATE_OPERATOR_LABELS: Record<string, string> = {
  "<": "Before",
  ">": "After",
  "<=": "On or Before",
  ">=": "On or After",
};

/** A field of a doctype's Filter menu, as `get_filter_meta` sends it. */
export type DocFilterField = {
  fieldname: string;
  label: string;
  fieldtype: string;
  kind: "text" | "select" | "link" | "number" | "date" | "check";
  operators: string[];
  options: string[] | null;
  doctype: string | null;
};

export type FilterMeta = { fields: DocFilterField[] };

const CHECK_OPTIONS: FilterOption[] = [
  { label: "Yes", value: "1" },
  { label: "No", value: "0" },
];

/** A server field as a Filter menu field. */
export function toFilterField(field: DocFilterField): FilterField {
  const isDate = field.fieldtype === "Date" || field.fieldtype === "Datetime";
  return {
    key: field.fieldname,
    label: field.label,
    control:
      field.kind === "check"
        ? "select"
        : field.fieldtype === "Datetime"
        ? "datetime"
        : field.kind,
    operators: field.operators.map((operator) => ({
      value: operator,
      label:
        (isDate && DATE_OPERATOR_LABELS[operator]) ||
        OPERATOR_LABELS[operator] ||
        operator,
    })),
    options:
      field.kind === "check"
        ? CHECK_OPTIONS
        : (field.options ?? []).map((option) => ({
            label: option,
            value: option,
          })),
    doctype: field.doctype ?? undefined,
    placeholder:
      field.kind === "text" || field.kind === "number"
        ? "Type a value"
        : "Pick a value",
  };
}

/**
 * The Filter menu's fields of `doctype`: every field Desk's list filter offers, from
 * `get_filter_meta`. `skip` leaves out fields the page filters with its own
 * parameters (the Candidates job menu and status).
 */
export function useFilterMeta(doctype: string, skip: string[] = []) {
  const call = useCachedCall<FilterMeta>(
    "next_hire.api.filters.get_filter_meta",
    () => ({ doctype })
  );
  const fields = computed<FilterField[]>(() =>
    (call.data?.fields ?? [])
      .filter((field) => !skip.includes(field.fieldname))
      .map(toFilterField)
  );
  return { fields, loading: computed(() => call.pending) };
}

export type SavedRow = [string, string, string];

function isSavedRows(value: unknown): value is SavedRow[] {
  return (
    Array.isArray(value) &&
    value.every(
      (row) =>
        Array.isArray(row) &&
        row.length === 3 &&
        row.every((part) => typeof part === "string")
    )
  );
}

/**
 * The Filter menu's own rows, kept in the URL under `filters` as JSON
 * `[field, operator, value]` rows. `rows` holds what the menu edits, drafts included;
 * `complete` the rows with a value, which the page sends and the URL keeps. Back and
 * forward load the URL's rows into the menu.
 */
export function useFilterConditions(key = "filters") {
  const saved = useQueryJson<SavedRow[]>(key, [], isSavedRows);
  const toRows = (rows: SavedRow[]): FilterRow[] =>
    rows.map(([field, operator, value]) => ({ field, operator, value }));
  const rows = ref<FilterRow[]>(toRows(saved.value));
  // Only rows with a value are sent, so picking a field or an operator does not reload.
  const complete = computed(() =>
    rows.value
      .filter((row) => row.value)
      .map((row) => [row.field, row.operator, row.value] as SavedRow)
  );
  watch(complete, (next) => (saved.value = next));
  watch(saved, (next) => {
    if (JSON.stringify(next) !== JSON.stringify(complete.value))
      rows.value = toRows(next);
  });
  return { rows, complete };
}
