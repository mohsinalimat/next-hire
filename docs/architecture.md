# Architecture

## Layers

```
Vue app (/next-hire, frappe-ui)
  -> standard Frappe APIs       frappe.client.get_list, /api/resource (documents and lists)
  -> next_hire.api.*            custom APIs only where needed: dashboard.py (aggregates)
    -> next_hire.utils           helpers more than one API uses: Period, counts, posted dates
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
| `next_hire/utils.py` | Helpers more than one API uses: `Period` (the date range), `count`, `count_by`, `posted_filters` and the date buckets |
| `next_hire/tests/` | Integration tests |
| `frontend/src/constants.ts` | Frontend copy of the constants: `DocType`, `APP_ROUTE`, `LOGIN_ROUTE`, `GUEST` |
| `frontend/src/data/boot.ts` | Reads the boot data: user, `canRead`, `canCreate` |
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
- Name new custom fields with the `nh_` prefix, in module Next Hire.

## Dashboard

The Dashboard reads `Job Opening`, `Job Applicant`, `Interview` (with `Interview Type`) and `Job Offer`, all stock HRMS.


`next_hire/api/dashboard.py` has one GET endpoint per card. A card loads, fails and refreshes on its own.

| Endpoint | Card | Read permission it checks |
|---|---|---|
| `get_summary` | KPI tiles | Job Applicant. A tile is `null` when the user cannot read Job Opening (open jobs) or Job Offer (hires, time to hire, acceptance rate) |
| `get_applications` | Total applications | Job Applicant |
| `get_funnel` | Recruitment funnel | Job Applicant, Interview, Job Offer |
| `get_applicant_sources` | Applicants by source | Job Applicant |
| `get_hire_sources` | Sources of hire | Job Applicant, Job Offer |
| `get_hires_by_department` | Hires by department | Job Applicant, Job Offer, Job Opening |
| `get_hiring_plan` | Hiring plan vs actual | Job Applicant, Job Offer, Job Opening |
| `get_time_to_hire` | Average time to hire by department | Job Applicant, Job Offer, Job Opening |
| `get_time_to_fill` | Time to fill by role type | Job Applicant, Job Opening |
| `get_job_pipeline` | Job pipeline | Job Applicant, Job Opening, Interview |
| `get_job_openings` | Job opening | Job Applicant, Job Opening |

Filters:

- The period cards take `from_date` and `to_date`. The default is the last 30 days. The range can be at most 366 days. The change figures compare with the period of the same length just before it.
- `get_time_to_fill` also takes `department`. Without it, the server picks the department with the most jobs.
- The two job tables take `search` (job title), `department`, `limit` (at most 100) and `offset`. They show open jobs now and do not use the date range.

Queries go through `frappe.get_list`, with `{"COUNT": "*"}` and `group_by` for counts, so the role permissions, user permissions and permission query conditions apply to each row. Do not use `frappe.get_all`, or `frappe.qb.from_`, which skip them.

When `get_list` cannot express a query (for example GROUP BY on DATE(creation)), build it with `frappe.qb.get_query(doctype, ..., ignore_permissions=False)` and extend it. That function adds the same permission conditions as `get_list`. Build every subquery the same way. The applications chart does this in `_applications_per_day`.

How each number is calculated:

| Number | Calculation |
|---|---|
| Hire | A submitted Job Offer with status Accepted, dated by `offer_date`. Draft offers do not count |
| Time to hire | Days from the Job Applicant `creation` to the accepted offer `offer_date` |
| Posted date of a job | `posted_on`, or `creation` when `posted_on` is empty. Filters use `posted_filters` (`next_hire/utils.py`), because Frappe compares an empty `posted_on` as the earliest date |
| Open jobs on a day | Posted on or before the day, with status Open or `closed_on` after the day |
| Funnel | One cohort: the applicants created in the period. Each later stage counts those applicants with an Interview, a Cleared Interview, a submitted Job Offer and an accepted submitted Job Offer, at any time. No stage can pass Applied |
| Hire rate (Sources of hire) | Of the applicants from a source created in the period, the share with an accepted submitted Job Offer. The hires and share columns count offers accepted in the period |
| Job pipeline stage columns | The Interview Types of the listed jobs' Interviews: the 5 most used, the rest in "Other interviews" |
| Active candidate | Every Job Applicant status except Accepted and Rejected |
| Hiring plan | `vacancies` of the jobs posted in each month |
| Time to fill | Days each job is open at the end of each week, for one department |
| Open positions | `vacancies` of open jobs whose posted date is not in the future |
| Job tables order | Job Opening: oldest posted date first. Job Pipeline: newest first. Both sort by the posted date above. A page reads two bounded lists (jobs with and without `posted_on`, each limited to `offset + limit`), merges them and cuts the page. The total comes from two counts |
| Hires by department | At most 7 rows, ordered by open positions. The rest, and hires with no department, go into a last "Others" row |
| Empty source or department | Shows as "Not set" |

No endpoint reads every applicant in a range: there can be hundreds of thousands.
- Applications per week or month are one query grouped by day, covering this period and the previous one.
- The funnel and the hire rate start from the interviews and offers created since the period start, then keep the applicants who applied in the period. A step for such an applicant is always created after the period start.
- The job tables read two bounded lists per page (see above).

Every field the Dashboard reads is a stock HRMS field or a standard Frappe column. Read a field that Next Hire does not own only when it is stock, or behind `has_field`.

## Security rules

- Every API uses `@frappe.whitelist()`. Reads accept GET only. Actions accept POST only.
- `get_context_for_dev` allows guests, accepts GET only, works only in developer mode, and returns no permissions to a guest. It is GET because the dev page has no CSRF token until it returns. No other API allows guests.
- `frappe.qb` counts and group-by queries skip doctype permissions. Check `frappe.has_permission` and add the permission query conditions to each such query.
- Do not send candidate email, phone or salary to a user who has only the Interviewer role.
