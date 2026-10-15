import { useCachedCall } from "../../../data/call";
import type { FilterField } from "../../../data/filters";
import type { Person } from "../../../data/people";

const API = "next_hire.api.candidates.";

/** Calls one Candidates endpoint, and again every time its params change. See `useCachedCall`. */
export function useCandidatesCall<T>(
  method: string,
  params: () => Record<string, unknown>
) {
  return useCachedCall<T>(API + method, params);
}

/** The Filter menu fields the server takes in `conditions` (see `CONDITIONS` in candidates.py). */
export const CONDITION_FIELDS: FilterField[] = [
  {
    key: "rating",
    label: "Rating",
    control: "select",
    placeholder: "Pick a rating",
    options: [1, 2, 3, 4, 5].map((stars) => ({
      label: `${stars} star${stars === 1 ? "" : "s"}`,
      value: String(stars),
    })),
    operators: [
      { label: "is at least", value: ">=" },
      { label: "is at most", value: "<=" },
      { label: "is", value: "=" },
    ],
  },
  {
    key: "source",
    label: "Source",
    control: "combobox",
    placeholder: "Pick a source",
    operators: [
      { label: "is", value: "=" },
      { label: "is not", value: "!=" },
    ],
  },
  {
    key: "applied_on",
    label: "Applied on",
    control: "date",
    operators: [
      { label: "is between", value: "between" },
      { label: "is after", value: ">" },
      { label: "is before", value: "<" },
      { label: "is on", value: "=" },
    ],
  },
];

export type NextStep = {
  kind: "interview" | "feedback" | "offer";
  label: string | null;
  date: string | null;
};

export type Candidate = {
  name: string;
  applicant_name: string;
  designation: string | null;
  job_opening: string | null;
  job_title: string | null;
  status: string;
  source: string | null;
  /** Stars out of 5, null when not rated. */
  rating: number | null;
  applied_on: string;
  last_activity: string;
  next_step: NextStep | null;
  owner: Person | null;
};

export type Candidates = { total: number; rows: Candidate[] };

export type Stages = {
  stages: { status: string; count: number }[];
  active: number;
};

/** The job menu: at most 10 open jobs (or the search matches) and the open job count. */
export type JobOptions = {
  total: number | null;
  jobs: { name: string; title: string; count: number }[];
};

export const SORTS = [
  { value: "last_activity", label: "Last activity" },
  { value: "applied", label: "Applied" },
  { value: "name", label: "Name" },
] as const;

export type SortValue = typeof SORTS[number]["value"];
