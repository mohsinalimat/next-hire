# Architecture

## Layers

```
Vue app (/next-hire, frappe-ui)
  -> standard Frappe APIs       frappe.client.get_list, /api/resource (documents and lists)
  -> next_hire.api.*            custom APIs only where needed: dashboard.py (aggregates)
    -> services                  stages adapter, metrics (planned)
      -> doctypes                Frappe, ERPNext, HRMS, next_hire
```

The Vue app reads documents and lists through the standard Frappe APIs, which apply the doctype permissions. A custom API exists only when the standard APIs cannot do the job, for example the Dashboard aggregates. Such an API does these steps:

1. Check `frappe.has_permission(doctype, "read", throw=True)`.
2. Limit the query to the rows the user can see.
3. Run grouped queries. Do not run one query per row.
4. Return a plain dict.

See [access-control.md](access-control.md).

## Folders

| Path | Purpose |
|---|---|
| `next_hire/constants.py` | Shared constants: doctype names, `APP_DOCTYPES`, `ENTRY_DOCTYPES`, routes, the redirect status |
| `next_hire/www/next_hire.py` | Frappe page hook for `/next-hire`. Sends guests to login, checks app access, adds the boot data |
| `next_hire/tests/` | Integration tests |
| `frontend/src/constants.ts` | Frontend copy of the constants: `DocType`, `APP_ROUTE`, `LOGIN_ROUTE`, `GUEST` |
| `frontend/src/data/boot.ts` | Reads the boot data: user, `canRead`, `canCreate` |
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
| `frappe_appointment` | Optional. Use it for interview scheduling where it helps. |

Rules:

- Next Hire must install and work on a bare Frappe + ERPNext + HRMS bench.
- Do not depend on private or company-specific apps. Do not read their doctypes or fields.
- Use an optional app only after `"<app>" in frappe.get_installed_apps()` returns true. Without it, the feature falls back to stock HRMS or hides.
- Do not add `override_doctype_class` or `override_whitelisted_methods` for HRMS or ERPNext doctypes. Other apps on the same bench can override them too. Put logic in `doc_events` (they stack across apps) or in `next_hire.api.*`.
- Read a field that Next Hire does not own only after `frappe.get_meta(doctype).has_field(fieldname)` returns true.
- Name new custom fields with the `nh_` prefix, in module Next Hire.

## Data sources for Home and Dashboard

| Data | Source |
|---|---|
| Jobs, open jobs, days open | `Job Opening` |
| Applications, sources, pipeline counts | `Job Applicant`, `Job Applicant Source` |
| Interviews, calendar, panel size | `Interview`, `Interview Detail` |
| Feedback received | `Interview Feedback` |
| Offers, hires, acceptance rate | `Job Offer` |
| Hiring plan | `Staffing Plan`, `Staffing Plan Detail` |
| Time off, out of office | HRMS `get_leave_details`, `Leave Application` |
| Tasks | Frappe `ToDo` |
| Notifications | Frappe `Notification Log` |

## Planned additions

| Change | Kind | Why |
|---|---|---|
| Next Hire Settings | Single doctype | Department hiring targets, days-open limits, offer validity, email templates |
| NH Applicant Stage Log | Doctype | Stage history for the funnel, stage breakdown and SLA |
| `Job Offer.nh_accepted_on`, `nh_valid_till`, `nh_offered_ctc` | Custom fields | Time to hire, hires in a date range, offer expiry |
| `Job Opening.nh_priority`, `nh_recruiter`, `nh_hiring_manager` | Custom fields | Job opening table columns, hiring manager scope |
| Hiring Manager | Role | Scoped access to own jobs |

## Security rules

- Every API uses `@frappe.whitelist()`. Reads accept GET only. Actions accept POST only.
- `get_context_for_dev` allows guests, accepts GET only, works only in developer mode, and returns no permissions to a guest. It is GET because the dev page has no CSRF token until it returns. No other API allows guests.
- `frappe.qb` counts and group-by queries skip doctype permissions. Check `frappe.has_permission` and add the permission query conditions to each such query.
- Do not send candidate email, phone or salary to a user who has only the Interviewer role.
- Rate-limit actions that send email (nudge, reminder).
