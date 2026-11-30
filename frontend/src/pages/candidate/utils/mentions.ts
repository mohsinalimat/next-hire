import { reactive } from "vue";
import { debounce } from "frappe-ui";
import { SEARCH_DELAY_MS } from "../../../data/debounce";
import { showError } from "../../../data/notify";
import { searchUsers, type Person } from "../../../data/people";

/**
 * The @ menu's search. The editor starts it on each key and opens the menu at once; the
 * menu (`MentionList`) shows `loading` until the answer comes. Only the latest search's
 * answer is kept.
 */
export const mentionSearch = reactive({
  people: [] as Person[],
  loading: false,
});

let latest = 0;
const send = debounce(async (query: string, search: number) => {
  try {
    const people = await searchUsers(query);
    if (search === latest) mentionSearch.people = people;
  } catch (error) {
    if (search === latest) {
      mentionSearch.people = [];
      showError(error, "Could not search people");
    }
  } finally {
    if (search === latest) mentionSearch.loading = false;
  }
}, SEARCH_DELAY_MS);

export function searchMentions(query: string): void {
  latest += 1;
  mentionSearch.loading = true;
  send(query, latest);
}
