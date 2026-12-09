# Staffing Plans page

What this page shows, the endpoints it calls and how its numbers are calculated. Rules that apply to every page are in [docs/architecture.md](../../../../docs/architecture.md) and [docs/frontend.md](../../../../docs/frontend.md).

Route: `/staffing-plans` (sidebar: Planning, as in HRMS's Recruitment sidebar, for users who can read Staffing Plan. A plan is the stock HRMS Staffing Plan: the positions a company plans to fill per designation, for a period. A job follows a plan through its `staffing_plan` field.

## API

`next_hire.api.staffing.get_plans(state?, search?, conditions?, limit, offset)` returns one page of plans, latest period first (`to_date`, then name), with `has_more`. `get_plans_count` counts the same filters after the rows load.

| Value | Calculation |
|---|---|
| State | Draft, Submitted or Cancelled, from `docstatus`. `state` filters by it |
| Search | Part of the plan name or the department. `%` and `_` match themselves, not any text (`like_pattern`) |
| Positions | The plan's vacancies, summed over its designations |
| Budget | The stock `total_estimated_budget`, in the company's default currency, grouped as that currency writes numbers (`number_format`) |
| Jobs | Job Openings whose `staffing_plan` is the plan. None when the user cannot read Job Opening |

The form comes from `next_hire.api.records` (`get_record_form`, `save_record`, `submit_record`, `cancel_record`) with the fields Desk shows. Delete uses `frappe.client.delete`. On save each row's current employees and open jobs of its designation are filled (`get_designation_counts`), as Desk's form does on the client; HRMS adds them to the vacancies. The dialog fetches them when a row's designation changes, and for every row when the company changes. An answer for a company no longer picked is dropped.

## Frontend

- Header: "Setup" (the section) and New Staffing Plan (users who can create one). "Staffing Plan", the doctype's name, is the title on the left of the toolbar row.
- Under it search (`?q=`, the plan name or department), Refresh, the status menu (`?state=`: All plans, Draft, Submitted, Cancelled) and Filter with every field Desk's filter offers ([docs/frontend.md](../../../../docs/frontend.md#filters)).
- Columns: Plan (with the department, or the company), Period (both dates with their year when the period crosses a year), Designations, Positions, Budget, Jobs, Status, Last updated. Numbers are right-aligned. The footer has the page sizes, Load More and the count.
- A row opens the plan in the shared record dialog (`components/setup/RecordDialog.vue`). `?open=<name>` opens it from a link (the Job page's Hiring plan tab), then leaves the URL.
- The dialog is the record form: a name for a new plan, then the fields in Desk's groups, with the Staffing Details table. A draft has Save, then Submit once saved, and Delete. A submitted plan is read only and has Cancel plan. A cancelled plan not yet replaced has Amend (`records.amend_record`, as Desk's Amend): it makes the draft copy that replaces it, named `<plan>-1`, with the same rows, and opens it to change and submit. Job approval follows a job's cancelled plan to its amendment. Submit, Delete and Cancel plan ask first in the footer.
