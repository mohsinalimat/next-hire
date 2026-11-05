import { watch, type Ref } from "vue";
import { call } from "frappe-ui";
import { DocType } from "../constants";
import { showError } from "./notify";
import type { RecordValues } from "./records";

/**
 * What a doctype's Desk form script does as you type, for the record dialog: values
 * Desk fills on the client. The server fills them again on save, so the dialog only
 * shows them sooner. Staffing Plan and Job Offer have one.
 */
export function useFormScript(
  doctype: () => string,
  values: Ref<RecordValues>
) {
  if (doctype() === DocType.STAFFING_PLAN) staffingPlanScript(values);
  if (doctype() === DocType.JOB_OFFER) jobOfferScript(values);
}

const TERMS_TEXT =
  "erpnext.setup.doctype.terms_and_conditions.terms_and_conditions.get_terms_and_conditions";

function jobOfferScript(values: Ref<RecordValues>) {
  // Each watcher reads the values object too: a new object is a load, not a pick.
  watch(
    () => [values.value, values.value.job_offer_term_template] as const,
    async ([record, template], [before]) => {
      if (record !== before || !template) return;
      try {
        const doc = await call<{ offer_terms?: Record<string, unknown>[] }>(
          "frappe.client.get",
          { doctype: "Job Offer Term Template", name: template }
        );
        if (values.value.job_offer_term_template !== template) return;
        values.value.offer_terms = (doc.offer_terms ?? []).map((row) => ({
          offer_term: row.offer_term,
          value: row.value,
        }));
      } catch (error) {
        showError(error, "Could not load the term template");
      }
    }
  );
  watch(
    () => [values.value, values.value.select_terms] as const,
    async ([record, terms], [before]) => {
      if (record !== before || !terms) return;
      try {
        const text = await call<string>(TERMS_TEXT, {
          template_name: terms,
          doc: values.value,
        });
        if (values.value.select_terms === terms) values.value.terms = text;
      } catch (error) {
        showError(error, "Could not load the terms and conditions");
      }
    }
  );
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
  // The designation each row had and the company, so counts are fetched only when
  // they change. A new company fetches every row again.
  let known: (string | null | undefined)[] = rows().map(
    (row) => row.designation
  );
  let knownCompany = values.value.company as string | null | undefined;
  // A record that loads (a new values object) is not a change: start from its rows.
  watch(
    () => values.value,
    () => {
      known = rows().map((row) => row.designation);
      knownCompany = values.value.company as string | null | undefined;
    },
    { flush: "sync" }
  );

  watch(
    () =>
      [values.value.company, ...rows().map((row) => row.designation)].join("|"),
    async () => {
      const company = values.value.company as string | null;
      const companyChanged = company !== knownCompany;
      const current = rows().map((row) => row.designation);
      const changed = current
        .map((designation, index) => ({ designation, index }))
        .filter(
          ({ designation, index }) =>
            designation && (companyChanged || designation !== known[index])
        );
      known = current;
      knownCompany = company;
      if (!company) return;
      for (const { designation, index } of changed) {
        try {
          const counts = await call<
            { employee_count: number; job_openings: number } | false
          >(COUNTS, { designation, company });
          // The answer is for a company or designation no longer picked: drop it.
          if (values.value.company !== company) return;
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
