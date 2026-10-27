// An interview opens where HR works with it: the Calendar's day view with the
// interview's side panel open (the canvas Calendar board), not a list or Desk.

/** The Calendar on the interview's day, with its panel open. */
export function interviewRoute(name: string, date: string | null) {
  return {
    name: "Calendar",
    query: { view: "day", ...(date ? { date } : {}), event: name },
  };
}

/** The Calendar with Schedule interview open for the candidate. */
export function scheduleRoute(applicant: string) {
  return { name: "Calendar", query: { new: "1", applicant } };
}

/** How the candidate answered the invite, or booked the slot themselves. */
export type CandidateReply =
  | "accepted"
  | "declined"
  | "maybe"
  | "booked"
  | "no_reply";

export const CANDIDATE_REPLY_BADGES: Record<
  CandidateReply,
  { label: string; theme: "green" | "red" | "amber" | "gray" }
> = {
  accepted: { label: "Accepted", theme: "green" },
  booked: { label: "Booked", theme: "green" },
  maybe: { label: "Maybe", theme: "amber" },
  declined: { label: "Declined", theme: "red" },
  no_reply: { label: "No reply", theme: "gray" },
};
