import { ref, watch, type Ref } from "vue";
import { debounce } from "frappe-ui";

/** How long after the last key a search or text filter is sent. */
export const SEARCH_DELAY_MS = 300;

/**
 * The trimmed value of `source`, `delay` ms after it stops changing: the search a
 * combobox's typed query sends. Text boxes use `components/DebouncedInput.vue`.
 */
export function useDebounced(
  source: () => string,
  delay = SEARCH_DELAY_MS
): Ref<string> {
  const value = ref(source().trim());
  const commit = debounce((text: string) => (value.value = text.trim()), delay);
  watch(source, (text) => commit(text));
  return value;
}
