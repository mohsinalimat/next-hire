# Access control

Next Hire uses the standard Frappe doctype permissions. It has no role map of its own. To change who sees what, change the role permissions on the doctype (Role Permissions Manager). Do not change the code.

## Boot data

`www/next_hire.py: get_boot` adds the boot data to the page:

| Key | Value |
|---|---|
| `csrf_token` | The session CSRF token |
| `user`, `full_name`, `first_name`, `user_image` | The logged-in user |
| `can_read` | The doctypes in `APP_DOCTYPES` (in `next_hire/constants.py`) that the user can read |
| `can_write` | The doctypes in `APP_DOCTYPES` that the user can change |
| `can_create` | The doctypes in `APP_DOCTYPES` that the user can create |
| `can_delete`, `can_submit`, `can_cancel` | The doctypes in `APP_DOCTYPES` that the user can delete, submit or cancel (Setup's record dialog and bulk actions) |
| `frappe_appointment` | True when frappe_appointment is installed. With it, the `can_*` lists also list its Appointment Group and User Appointment Availability, by its own permissions: Appointment Manager or System Manager for appointment groups, anyone for their own availability. Next Hire adds no permissions for them; the Administrator gives HR the Appointment Manager role |
| `time_zone` | The site's time zone (System Settings). Interview dates and times are in it, so the frontend reads "now" on that clock (`siteNow` in `data/format.ts`) |

The lists are Frappe's own boot lists (`frappe.get_user()`, the ones Desk's boot sends), cut down to the app's doctypes. They follow the role permissions and shared documents. Frappe leaves Single doctypes out of `can_create`, and Next Hire Settings is never created from the app. Its `can_submit` and `can_cancel` can list a doctype that is not submittable; the frontend offers Submit and Cancel only on submittable doctypes.

The dev server serves the page without Frappe. `main.ts` gets the same data from `get_context_for_dev`. It works only in developer mode, and it applies the same app access check as the page. A guest gets the guest boot data, so the app can send them to login. A user without app access gets a PermissionError: `main.ts` marks the app as denied (`denyAppAccess` in `data/boot.ts`), and `App.vue` shows "No-Access"

The frontend reads the boot data through `frontend/src/data/boot.ts`: `canRead(doctype)`, `canWrite(doctype)`, `canCreate(doctype)` and `canReadAll(...doctypes)`.

## Three levels of checks

| Level | Check | Result when it fails |
|---|---|---|
| App | `get_context` calls `has_app_access`: the user must be a System User and read one of `ENTRY_DOCTYPES` (Job Applicant or Interview) | Frappe shows its own permission error page |
| Route and sidebar | `route.meta.doctype` must be in `can_read` | The sidebar hides the item. `App.vue` shows No access at the same URL, and the page is not rendered, so it calls no API. |
| Component | `v-if` with `canRead(DocType.<NAME>)` on the card | The card is not rendered, so it never calls its API |

These checks only keep the UI clean. The real guard is on the server: every API reads through `frappe.get_list` or checks `frappe.has_permission`. Any user can call an API directly.

| Route | Doctype |
|---|---|
| `/` Home | none (app access is enough) |
| `/dashboard`, `/candidates`, `/job-pipeline` | Job Applicant |
| `/jobs` | Job Opening |
| `/calendar` | Interview |

| Home card | Doctype |
|---|---|
| Greeting line, KPI tiles | Each number needs its own doctype: Job Opening, Job Applicant, Interview, Job Offer, Employee (joined), ToDo. A tile the user cannot read is left out |
| Applicants to review | Job Applicant |
| Schedule, month calendar, Pending feedback, Evaluations | Interview |
| Out of office line (interviewers of today's interviews) | Leave Application and Interview |
| Feedback button on an interview | Job Applicant (it opens the Candidate page) |
| Jobs (Add new: create on Job Opening) | Job Opening |
| My ToDos (Add: create on ToDo) | ToDo |
| Offers in flight (Nudge: email on the Job Offer, and a reminder template in Next Hire Settings) | Job Offer |
| Pending feedback Remind | Email on the Interview, and the feedback reminder template in HR Settings |
| Send email, Reply and Reply all on the Candidate page | Email on the Job Applicant. The From picker lists every Email Account with Enable Outgoing on, by name and address only, without a permission on Email Account: as in Desk, who may email the candidate may send from the team's accounts. A template needs read on the Email Template. The address search lists the candidate and enabled desk users by name and address, and Contacts only with read on Contact |
| Your time-off balances (Request time off: create on Leave Application) | Leave Application |

| Jobs and Candidates action | Permission |
|---|---|
| Create job | Create on Job Opening |
| Add candidate | Create on Job Applicant |
| Drag a board card to another stage | Write on Job Applicant. The server checks it again in `frappe.client.set_value` |
| Job checkboxes and the bulk Open and Close | Write on Job Opening. The server saves each job, so it checks write per job |
| Move to stage on the Candidate page | Write on Job Applicant. The server also checks that the stage is one of the job's stages |
| Candidate checkboxes and bulk Edit stage or status | Write on Job Applicant. The server saves each candidate, so it checks write per candidate |
| Bulk Schedule interviews | Write on Job Applicant and Interview. The server saves each candidate and Interview |
| Staffing Plan in the sidebar | Read on Staffing Plan. New, Save, Submit, Cancel plan and Delete follow the create, write, submit, cancel and delete permissions |
| Careers page and Referral link on the Job page | Read on the job, for an open job when Next Hire Settings has a careers site. The referrer picker uses the select permission on Employee |
| Settings in the app menu (top of the sidebar) | Every user. Profile, Notifications and Integrations show for all. General, Jobs, Interviews, Offers and Match scoring need read on Next Hire Settings; Hiring stages and Recruitment funnel also need read on Interview Stage and Recruitment Funnel. A panel's controls are enabled only with write |
| Pipeline, filled, new and last activity on Jobs | Read on Job Applicant. Otherwise the API sends `null` and the page shows "—" |

| Dashboard card | Doctypes |
|---|---|
| KPI tiles, Total applications, Applicants by source | Job Applicant. The open jobs tile also needs Job Opening, the joined and time to hire tiles need Employee, and the acceptance tile needs Job Offer |
| Recruitment funnel | Job Applicant, Employee. Without read on Stage Log a candidate counts by their current stage only |
| Sources of hire | Job Applicant, Employee |
| Hires by department, Hiring plan vs actual, Average time to hire | Job Applicant, Employee, Job Opening. The plan also needs Staffing Plan; without it the card shows the actual hires only |
| Job pipeline | Job Applicant, Job Opening |

`pages/dashboard/index.vue` uses `canReadAll(...)` with the same doctypes as the API check, so a card that the API would refuse is not rendered.

With the stock HRMS permissions, an Interviewer sees Home (schedule, calendar, tasks, pending feedback, evaluations, time off), Calendar and Tasks. HR User and HR Manager see everything. A site that changes the role permissions gets a different result, and that is correct: the app follows the site.

Home has one exception. A user without an HR role (`HR_STAFF_ROLES` in `constants.py`: System Manager, HR Manager, HR User) is a panel member, and stock HRMS lets an Interviewer read every Interview. So `home.py` narrows the schedule, the interview numbers, the mini calendar, Out of office, Pending feedback and Evaluations to the interviews the user is on (`on_my_panel` in `utils.py`), Pending feedback to the feedback they owe, and leaves out the hiring tiles, the Jobs card and Applicants to review (`hr_staff` in the boot data). Remind and Nudge are HR's: `can_remind` and `can_nudge` are false for a panel member and the endpoints refuse them.

Job Opening is not an entry doctype. Many sites give it public (Guest) read for a job board, and every logged-in user has the Guest role. Website users never get in, whatever the doctype permissions say.

Field permission levels are followed too: the Candidate page sends a candidate's expected salary only to users who can read the salary fields' level (`can_see_salary` in `candidate.py`). careers keeps those fields on level 1, so on such a site the roles with level-1 read on Job Applicant see salary, in Next Hire as in Desk.

Stage Log follows its Job Applicant. Its role rules give HR User, HR Manager and Interviewer read (an Interviewer reads the Activity tab of the candidates they can read; Rejection Reason gives Interviewer read too, so they can reject with a reason), but `permission_query_conditions` and `has_permission` (`stage_log.py`) also require read on the log's applicant. So a recruiter limited to some jobs or applicants by user permissions reads only those candidates' history. A deleted Job Applicant takes its Stage Logs with it (`on_applicant_trash` in `pipeline.py`), so the link never blocks a delete or a personal data deletion request. `next_hire/tests/test_stage_log.py` covers both.

Status Log follows its Job Applicant the same way: the same role rules, Stage Log's `has_permission` and the same list condition (`status_log.py`, through `stage_log.applicant_log_conditions`), and it is deleted with the applicant. `next_hire/tests/test_status_log.py` covers both.

`TestPageEntry` in `next_hire/tests/test_boot.py` covers the gates: the guest redirect, a denied user on the page and on `get_context_for_dev`, and the developer mode check. The other tests compare the boot lists with `frappe.has_permission`. They do not assume the stock role permissions, so they pass on a site that changes them.

Job Applicant's Source Name (`source_name`, the employee who referred the candidate) ignores user permissions (a property setter in `setup.PROPERTY_SETTERS`). HRMS gives an employee's user an Employee User Permission that applies to all doctypes, so without it an HR user could not open any candidate referred by someone else. Access to the candidate still follows Job Applicant's role permissions and its other user permissions; the referrer's Employee record keeps its own permissions.

## How a page load is checked

1. The browser opens `/next-hire/...`.
2. `get_context` sends a guest to `/login` with HTTP 302. It stops a user without app access with a permission error.
3. The page loads with the boot data.
4. `App.vue` checks `route.meta.doctype` against `can_read` (`canOpen` in `router.ts`). If the user cannot read it, it shows No access in place of the page. The URL stays, so reload and back work, and the user can share the link with someone who has access.
5. If the boot data is missing for another reason (only on the dev server, when the site is down or the proxy is missing), the router throws and the app shows the error page. A PermissionError is not this case: it shows No access.

## Errors

`frontend/src/data/error.ts` sets `app.config.errorHandler`, and `router.onError` uses it too. A render error, a failed route guard or a page chunk that does not load shows `ErrorPage.vue`: "Something went wrong" and a Reload button. On the dev server it also shows the error message.

A failed API call does not open the error page. frappe-ui resources handle their own errors.

## Add a protected page

1. If the page shows a doctype that is not in `APP_DOCTYPES`, add the doctype to both constants files: a name and an `APP_DOCTYPES` entry in `next_hire/constants.py`, and a `DocType` entry in `frontend/src/constants.ts`.
2. Add the route in `frontend/src/router.ts` with `meta: { doctype: DocType.<NAME> }`.
3. For a sidebar item, add `nav: { label, icon }` to the same `meta`. The route order is the sidebar order.
4. Nothing else is needed for No access: `App.vue` shows it for any route whose `meta.doctype` the user cannot read.
5. Put `v-if` with `canRead(DocType.<NAME>)` on each card that shows a different doctype.

## APIs

Use the standard Frappe APIs (`frappe.client.get_list`, `/api/resource`, frappe-ui `createListResource` and `createDocumentResource`) for documents and lists. They apply the permissions.

Add a custom API in `next_hire/api/<area>.py` only when the standard APIs cannot do the job, for example the Dashboard aggregates. A custom API must:

1. Use `@frappe.whitelist(methods=["GET"])` for a read, or `methods=["POST"]` for an action.
2. Call `frappe.has_permission(doctype, "read", throw=True)` on the first line.
3. Read through `frappe.get_list`. If it uses `frappe.qb` for counts or group-by, add the permission query conditions itself, because `frappe.qb` skips them.
