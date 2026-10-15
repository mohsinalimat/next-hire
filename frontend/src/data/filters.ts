import { computed, type Ref, type WritableComputedRef } from "vue";

/** One row of the Filter menu. A row without a value is a draft and is not sent. */
export type FilterRow = { field: string; operator: string; value: string };

export type FilterOption = { label: string; value: string };

/** A field the Filter menu offers. */
export type FilterField = {
  key: string;
  label: string;
  operators: FilterOption[];
  /** The value control. A "date" field uses a date range picker for "between". */
  control: "text" | "select" | "combobox" | "date";
  options?: FilterOption[];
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
 * All the Filter menu rows of a page: first the toolbar filters that have a value,
 * then the menu's own rows (`conditions`). Writing the rows back sets the toolbar
 * filters from their rows and keeps the rest in `conditions`. A toolbar field row
 * still without a value stays in `conditions` as a draft until it gets one.
 */
export function useFilterRows(
  toolbar: Record<string, ToolbarFilter>,
  conditions: Ref<FilterRow[]>
): WritableComputedRef<FilterRow[]> {
  return computed({
    get: () => [
      ...Object.entries(toolbar)
        .filter(([, filter]) => filter.value.value)
        .map(([field, filter]) => ({
          field,
          operator: filter.operator,
          value: filter.value.value,
        })),
      ...conditions.value,
    ],
    set: (rows) => {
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
