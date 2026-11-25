import type { StatusTheme } from "./status";

const API = "next_hire.api.staffing.";
export const GET_PLANS = API + "get_plans";
export const GET_PLANS_COUNT = API + "get_plans_count";

/** A Staffing Plan's docstatus as a word. */
export type PlanState = "draft" | "submitted" | "cancelled";
export const PLAN_STATES: Record<
  PlanState,
  { label: string; theme: StatusTheme }
> = {
  draft: { label: "Draft", theme: "gray" },
  submitted: { label: "Submitted", theme: "green" },
  cancelled: { label: "Cancelled", theme: "red" },
};

/** One row of the Staffing Plans list. */
export type PlanRow = {
  name: string;
  company: string;
  department: string | null;
  from_date: string;
  to_date: string;
  /** The total estimated budget, in the company's currency. */
  budget: number;
  currency: string | null;
  /** How the currency writes numbers (Frappe's), such as "#,##,###.##" for INR. */
  number_format: string;
  /** Planned vacancies, summed over the designations. */
  positions: number;
  designations: string[];
  /** Job Openings that follow the plan; null when the user cannot read Job Opening. */
  jobs: number | null;
  state: PlanState;
  modified: string;
};

export type Plans = { has_more: boolean; rows: PlanRow[] };

/** The Staffing Plans page, opening one plan. */
export function planRoute(name: string) {
  return { name: "StaffingPlans", query: { open: name } };
}
