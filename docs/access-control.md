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

`frappe.has_permission` builds the lists, so they follow the role permissions, user permissions and permission hooks on each doctype.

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
| `/dashboard`, `/candidates`, `/messages`, `/job-pipeline` | Job Applicant |
| `/jobs` | Job Opening |
| `/calendar` | Interview |
| `/tasks` | ToDo |

| Home card | Doctype |
|---|---|
| Greeting line, KPI tiles | Each number needs its own doctype: Job Opening, Job Applicant, Interview, Job Offer, ToDo. A tile the user cannot read is left out |
| Applicants to review (Shortlist and Reject: write on Job Applicant) | Job Applicant |
| Schedule, month calendar, Pending feedback, Evaluations | Interview |
| Out of office line | Leave Application |
| Jobs (Add new: create on Job Opening) | Job Opening |
| My ToDos (Add: create on ToDo) | ToDo |
| Offers in flight | Job Offer |
| Your time-off balances (Request time off: create on Leave Application) | Leave Application |

| Jobs and Candidates action | Permission |
|---|---|
| Create job | Create on Job Opening |
| Add candidate | Create on Job Applicant |
| Drag a board card to another stage | Write on Job Applicant. The server checks it again in `frappe.client.set_value` |
| Pipeline, filled, new and last activity on Jobs | Read on Job Applicant. Otherwise the API sends `null` and the page shows "—" |

| Dashboard card | Doctypes |
|---|---|
| KPI tiles, Total applications, Applicants by source | Job Applicant. The open jobs tile also needs Job Opening, and the hires, time to hire and acceptance tiles need Job Offer |
| Recruitment funnel | Job Applicant, Interview, Job Offer |
| Sources of hire | Job Applicant, Job Offer |
| Hires by department, Hiring plan vs actual, Average time to hire | Job Applicant, Job Offer, Job Opening |
| Time to fill, Job opening | Job Applicant, Job Opening |
| Job pipeline | Job Applicant, Job Opening, Interview |

`pages/dashboard/index.vue` uses `canReadAll(...)` with the same doctypes as the API check, so a card that the API would refuse is not rendered.

With the stock HRMS permissions, an Interviewer sees Home (schedule, calendar, tasks, pending feedback, evaluations, time off), Calendar and Tasks. HR User and HR Manager see everything. A site that changes the role permissions gets a different result, and that is correct: the app follows the site.

Job Opening is not an entry doctype. Many sites give it public (Guest) read for a job board, and every logged-in user has the Guest role. Website users never get in, whatever the doctype permissions say.

`TestPageEntry` in `next_hire/tests/test_boot.py` covers the gates: the guest redirect, a denied user on the page and on `get_context_for_dev`, and the developer mode check. The other tests compare the boot lists with `frappe.has_permission`. They do not assume the stock role permissions, so they pass on a site that changes them.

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
