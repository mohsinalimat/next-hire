import { watch, type Ref } from "vue";
import { call } from "frappe-ui";
import { DocType } from "../constants";
import { showError } from "./notify";
import type { RecordValues } from "./records";

/**
 * What a doctype's Desk form script does as you type, for the record dialog: values
 * Desk fills on the client. The server fills them again on save, so the dialog only
 * shows them sooner. Only Staffing Plan has one.
 */
export function useFormScript(
  doctype: () => string,
  values: Ref<RecordValues>
) {
  if (doctype() === DocType.STAFFING_PLAN) staffingPlanScript(values);
}

type StaffingRow = {
  designation?: string | null;
  vacancies?: number | null;
  current_count?: number | null;
  current_openings?: number | null;
  number_of_positions?: number | null;
  estimated_cost_per_position?: number | null;
  total_estimated_cost?: number | null;
  [field: string]: unknown;
};

const COUNTS =
  "hrms.hr.doctype.staffing_plan.staffing_plan.get_designation_counts";
const whole = (value: unknown) => Math.trunc(Number(value) || 0);

/**
 * HRMS's Staffing Plan form: picking a designation fetches its current employees and
 * open jobs; Number of Positions is the vacancies plus the current employees; each
 * row's Total Estimated Cost is vacancies times the cost per position, and the plan's
 * Total Estimated Budget is their sum.
 */
function staffingPlanScript(values: Ref<RecordValues>) {
  const rows = () =>
    (values.value.staffing_details as StaffingRow[] | null) ?? [];
  // The designation each row had, so a count is fetched only when it changes.
  let known: (string | null | undefined)[] = rows().map(
    (row) => row.designation
  );
  // A record that loads (a new values object) is not a change: start from its rows.
  watch(
    () => values.value,
    () => (known = rows().map((row) => row.designation)),
    { flush: "sync" }
  );

  watch(
    () =>
      [values.value.company, ...rows().map((row) => row.designation)].join("|"),
    async () => {
      const company = values.value.company as string | null;
      const current = rows().map((row) => row.designation);
      const changed = current
        .map((designation, index) => ({ designation, index }))
        .filter(
          ({ designation, index }) =>
            designation && designation !== known[index]
        );
      known = current;
      if (!company) return;
      for (const { designation, index } of changed) {
        try {
          const counts = await call<
            { employee_count: number; job_openings: number } | false
          >(COUNTS, { designation, company });
          const row = rows()[index];
          if (!counts || !row || row.designation !== designation) continue;
          setRow(index, {
            current_count: counts.employee_count,
            current_openings: counts.job_openings,
          });
        } catch (error) {
          showError(error, "Could not count the employees of the designation");
        }
      }
    }
  );

  watch(
    () =>
      rows()
        .map((row) =>
          [
            row.vacancies,
            row.current_count,
            row.estimated_cost_per_position,
          ].join(",")
        )
        .join("|"),
    () => {
      let budget = 0;
      rows().forEach((row, index) => {
        const vacancies = whole(row.vacancies);
        const positions = vacancies + whole(row.current_count);
        const cost =
          vacancies > 0 && row.estimated_cost_per_position
            ? vacancies * Number(row.estimated_cost_per_position)
            : 0;
        budget += cost;
        if (
          whole(row.number_of_positions) !== positions ||
          Number(row.total_estimated_cost ?? 0) !== cost
        )
          setRow(index, {
            number_of_positions: positions,
            total_estimated_cost: cost,
          });
      });
      if (Number(values.value.total_estimated_budget ?? 0) !== budget)
        values.value.total_estimated_budget = budget;
    }
  );

  function setRow(index: number, change: Partial<StaffingRow>) {
    values.value.staffing_details = rows().map((row, at) =>
      at === index ? { ...row, ...change } : row
    );
  }
}
