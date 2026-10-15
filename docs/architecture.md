# Architecture

## Layers

```
Vue app (/next-hire, frappe-ui)
  -> standard Frappe APIs       frappe.client.get_list, /api/resource (documents and lists)
  -> next_hire.api.*            custom APIs only where needed: dashboard.py, home.py, jobs.py, candidates.py
    -> next_hire.utils           helpers more than one API uses: Period, counts, posted dates, statuses, users
      -> doctypes                Frappe, ERPNext, HRMS, next_hire
```

The Vue app reads documents and lists through the standard Frappe APIs, which apply the doctype permissions. A custom API exists only when the standard APIs cannot do the job, for example the Dashboard aggregates. Such an API does these steps:

1. Check `frappe.has_permission(doctype, "read", throw=True)`.
2. Limit the query to the rows the user can see.
3. Run grouped queries. Do not run one query per row.
4. Return a plain dict.

See [access-control.md](access-control.md).

Put an endpoint's queries and calculations in its own API file, below the endpoints. Move a helper to `next_hire/utils.py` only when a second API file needs it.

## Folders

| Path | Purpose |
|---|---|
| `next_hire/constants.py` | Shared constants: doctype names, `APP_DOCTYPES`, `ENTRY_DOCTYPES`, routes, the redirect status |
| `next_hire/www/next_hire.py` | Frappe page hook for `/next-hire`. Sends guests to login, checks app access, adds the boot data |
| `next_hire/api/dashboard.py` | Dashboard endpoints, one per card, with their queries. Each checks read permission on the doctypes its card counts. Helpers only the Dashboard uses are at the bottom |
| `next_hire/api/home.py` | Home endpoints, one per card. The jobs card calls `jobs.get_jobs` |
| `next_hire/api/jobs.py` | Jobs page endpoints: `get_summary` (tabs and subtitle) and `get_jobs` (one page of jobs) |
| `next_hire/api/candidates.py` | Candidates page endpoints: `get_candidates` (list and board columns), `get_stages` (counts per stage for the header, the board columns and the Stage filter) and `get_job_options` (the job menu) |
| `next_hire/utils.py` | Helpers more than one API uses: `Period` (the date range), `count`, `count_by`, `posted_filters`, the date buckets, `check_read`, `page_size`, `posted_on`, `applicant_statuses`, `active_statuses` and `user_info` |
| `next_hire/tests/` | Integration tests |
| `frontend/src/constants.ts` | Frontend copy of the constants: `DocType`, `APP_ROUTE`, `LOGIN_ROUTE`, `GUEST` |
| `frontend/src/data/boot.ts` | Reads the boot data: user, `canRead`, `canWrite`, `canCreate`, `canReadAll` |
| `frontend/src/data/call.ts` | `useCachedCall`: calls a whitelisted method again when its params change, stale while revalidate, with `reload()`. Every page uses it |
| `frontend/src/data/format.ts` | Date, time and plural labels for Home, Jobs and Candidates |
| `frontend/src/data/desk.ts` | `deskUrl(doctype, name?)`: the Desk form of a document, or its new form |
| `frontend/src/data/jobs.ts` | `useJobsCall` and the job types. Home and Jobs use them |
| `frontend/src/data/applicant.ts` | `setApplicantStatus` (through `frappe.client.set_value`) and `ratingStars` |
| `frontend/src/pages/home/` | Home page: `index.vue`, one component per card, `utils/api.ts` (types, `useHomeCall`) |
| `frontend/src/pages/jobs/` | Jobs page: `index.vue`, `PipelineBar`, `utils/pipeline.ts` (segment colors, days-open limits) |
| `frontend/src/pages/candidates/` | Candidates page: `index.vue`, job menu, list table, board column, next step, `utils/api.ts`. The Filter menu is the shared `components/FilterMenu.vue` |
| `frontend/src/components/DataTable.vue` | Every data table: `frappe-ui/list` with a sticky header, resizable columns, a `#cell` slot, row links, and skeleton rows for loading and empty |
| `frontend/src/components/ShareCareersButton.vue` | Copies the HRMS job portal link (`CAREERS_ROUTE`). Jobs and Candidates use it |
| `frontend/src/pages/dashboard/index.vue` | Dashboard page: date range, card layout, which cards the user can see |
| `frontend/src/pages/dashboard/components/` | One component per Dashboard card, plus the parts only the Dashboard uses (`TrendChart`, `ChangeNote`, `JobTableToolbar`). Each card owns its API call |
| `frontend/src/pages/dashboard/utils/` | Dashboard-only helpers: `api.ts` (response types, `useDashboardCall`, `canReadAll`, `periodFromDays`), `format.ts` (labels, days, months), `chart.ts` (colors, axis ticks) |
| `frontend/src/data/status.ts` | `statusTheme(doctype, status)`: the badge color for each stock HRMS status |
| `frontend/src/components/StatusBadge.vue` | Status badge with the shared colors. Use it wherever a status shows |
| `frontend/src/data/error.ts` | Global error handler and the error state |
| `frontend/src/router.ts` | Routes, sidebar items (`meta.nav`) and the route guard |
| `frontend/src/pages/ErrorPage.vue` | "Something went wrong" page |
| `frontend/src/components/AppSidebar.vue` | Sidebar |
| `frontend/src/components/SearchPalette.vue` | Search dialog |
| `frontend/src/components/PageLoading.vue` | Page spinner |
| `frontend/src/components/SectionCard.vue` | Card frame: title, info tooltip, badge, actions |
| `frontend/src/components/state/` | `DataState` (loading, empty, content) and `EmptyState` (overlay message) |
| `frontend/src/components/skeleton/` | Skeleton shapes: list, table, charts, stats, calendar |
| `frontend/src/components/PageMessage.vue` | Full-page message for Coming soon, No access, the error page |

`www/next_hire.py` must keep the name `get_context`, and the file name must use an underscore. Frappe maps the page `next-hire` to the module `next_hire.py` and calls `get_context` by name. A file called `next-hire.py` never runs. The dev server gets the boot data from `get_context_for_dev` in the same file.

## Where frontend code goes

- `src/components/` holds only components that more than one page uses, for example `SectionCard`, `DataState` and the skeletons.
- A page with its own parts is a folder: `src/pages/<page>/index.vue`, with `components/` and `utils/` next to it. Code that only that page uses stays in that folder.
- The page folder has a `README.md` for that page: what it shows, its endpoints, how its numbers are calculated, and its UI. Update it in the same change as the page.
- Move a component or helper to `src/components/` or `src/data/` only when a second page needs it.

## Constants

Put doctype names, routes, user names, statuses and other fixed values in `next_hire/constants.py` (backend) and `frontend/src/constants.ts` (frontend). Import them by name. Do not repeat the literal string in another file.

- The two files are copies. When you add or rename a doctype, change both.
- `canRead`, `canCreate` and `route.meta.doctype` accept only a `DocTypeName`, so a doctype name with a typo fails the type check.
- `APP_ROUTE` must match in both files. `vite.config.ts` and `hooks.py` read it from there.
- Keep a value that only one function uses (for example the search debounce delay) next to that function.

## Dependencies

Next Hire is open source. It uses only open-source apps.

| App | Kind |
|---|---|
| `frappe`, `erpnext`, `hrms` | Required. Declared in `required_apps` in `hooks.py`. |

Rules:

- Next Hire must install and work on a bare Frappe + ERPNext + HRMS bench.
- Do not depend on private or company-specific apps. Do not read their doctypes or fields.
- Use an optional app only after `"<app>" in frappe.get_installed_apps()` returns true. Without it, the feature falls back to stock HRMS or hides.
- Do not add `override_doctype_class` or `override_whitelisted_methods` for HRMS or ERPNext doctypes. Other apps on the same bench can override them too. Put logic in `doc_events` (they stack across apps) or in `next_hire.api.*`.
- Read a field that Next Hire does not own only after `frappe.get_meta(doctype).has_field(fieldname)` returns true.
- Name new custom fields with the `custom_nh_` prefix, in module Next Hire.

## Pages

Each page documents itself in a `README.md` in its folder: what it shows, its endpoints, how its numbers are calculated, and its UI. Put a page's details there, not in this file. This file keeps only what applies to the whole app.

| Page | Documentation |
|---|---|
| Dashboard | [frontend/src/pages/dashboard/README.md](../frontend/src/pages/dashboard/README.md) |
| Home | [frontend/src/pages/home/README.md](../frontend/src/pages/home/README.md) |
| Jobs | [frontend/src/pages/jobs/README.md](../frontend/src/pages/jobs/README.md) |
| Candidates | [frontend/src/pages/candidates/README.md](../frontend/src/pages/candidates/README.md) |

## Security rules

- Every API uses `@frappe.whitelist()`. Reads accept GET only. Actions accept POST only.
- `get_context_for_dev` allows guests, accepts GET only, works only in developer mode, and returns no permissions to a guest. It is GET because the dev page has no CSRF token until it returns. No other API allows guests.
- `frappe.qb` counts and group-by queries skip doctype permissions. Check `frappe.has_permission` and add the permission query conditions to each such query.
- Do not send candidate email, phone or salary to a user who has only the Interviewer role. The candidate endpoints return no email or phone. Search can match the email, the same as the search palette.
- `user_info` reads User with `frappe.get_all`: only the full name and image, which Desk shows to every desk user.
- The panel progress reads Interview Feedback with `frappe.get_all`, only the interview and interviewer of submitted feedback, and only for interviews the user can read. An interviewer can read only their own feedback, so the progress would look incomplete otherwise. The feedback itself is never returned.
