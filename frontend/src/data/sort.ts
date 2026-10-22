import { computed } from "vue";
import { useQueryState } from "./query";

export type SortOrder = "asc" | "desc";

/** One sort field: the API key, its label, and the direction it starts in. */
export type SortOption<T extends string = string> = {
  value: T;
  label: string;
  order: SortOrder;
};

/**
 * The sort field and direction of a list, kept in the URL as `sort` and `order`.
 * Picking a field starts it in its own direction (names A to Z, dates newest
 * first), so `order` is in the URL only when the user flipped it.
 */
export function useSort<T extends string>(
  options: readonly SortOption<T>[],
  fallback: T
) {
  const sort = useQueryState<T>(
    "sort",
    fallback,
    options.map((option) => option.value)
  );
  const flipped = useQueryState<SortOrder | "">("order", "", ["asc", "desc"]);
  const natural = computed(
    () => options.find((option) => option.value === sort.value)?.order ?? "desc"
  );
  const order = computed<SortOrder>({
    get: () => flipped.value || natural.value,
    set: (value) => (flipped.value = value === natural.value ? "" : value),
  });
  const field = computed<T>({
    get: () => sort.value,
    set: (value) => {
      flipped.value = "";
      sort.value = value;
    },
  });
  return { sort: field, order };
}
