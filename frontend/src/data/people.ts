import { API, getCall } from "./call";
import type { TeamPerson } from "./jobForm";

/** A user as the APIs send it, for avatars. */
export type Person = {
  user: string;
  full_name: string;
  image: string | null;
  /** The designation of the user's active Employee, when they have one. */
  designation?: string | null;
};

/**
 * A user's name, image and designation, for a user ID a picker returned. A GET, as
 * `search_users` allows only GET (frappe-ui's `call` always POSTs).
 */
export async function personOf(user: string): Promise<Person> {
  const fallback: Person = { user, full_name: user, image: null };
  try {
    // An exact lookup: a text search can rank another user with a similar ID first.
    const params = new URLSearchParams({ user });
    const response = await fetch(
      `${API}next_hire.api.people.search_users?${params}`,
      { headers: { Accept: "application/json" } }
    );
    if (!response.ok) return fallback;
    const rows = ((await response.json()).data ?? []) as Person[];
    return rows.find((row) => row.user === user) ?? fallback;
  } catch {
    // The ID still works on the panel; only the name and avatar are missing.
    return fallback;
  }
}

/**
 * Enabled desk users whose name or email matches `txt`, holders of a hiring role first
 * (`people.search_users`, at most 10). For the @ mentions of a note.
 */
export function searchUsers(txt: string): Promise<Person[]> {
  return getCall<Person[]>("next_hire.api.people.search_users", {
    txt,
    hiring_first: 1,
  });
}

/**
 * The User or Employee behind each address (`people.get_people_by_email`), for the Team
 * of a stage. An address that is neither is left out. A GET, as the endpoint allows.
 */
export async function peopleByEmail(
  emails: string[]
): Promise<Record<string, TeamPerson>> {
  if (!emails.length) return {};
  try {
    const params = new URLSearchParams({ emails: JSON.stringify(emails) });
    const response = await fetch(
      `${API}next_hire.api.people.get_people_by_email?${params}`,
      { headers: { Accept: "application/json" } }
    );
    if (!response.ok) return {};
    return ((await response.json()).data ?? {}) as Record<string, TeamPerson>;
  } catch {
    // The addresses still show, as gray avatars.
    return {};
  }
}
