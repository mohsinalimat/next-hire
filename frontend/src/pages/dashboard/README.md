# Dashboard page

What this page shows, the endpoints it calls and how its numbers are calculated. Rules that apply to every page are in [docs/architecture.md](../../../../docs/architecture.md) and [docs/frontend.md](../../../../docs/frontend.md).

## API

The Dashboard reads the stock HRMS `Job Opening`, `Job Applicant`, `Interview`, `Job Offer`, `Employee` and `Staffing Plan`, and Next Hire's `Interview Stage`, `Stage Log` and `Recruitment Funnel`.


`next_hire/api/dashboard.py` has one GET endpoint per card. A card loads, fails and refreshes on its own.

| Endpoint | Card | Read permission it checks |
|---|---|---|
| `get_summary` | KPI tiles | Job Applicant. A tile is `null` when the user cannot read Job Opening (open jobs), Employee (joined, time to hire) or Job Offer (acceptance rate) |
| `get_applications` | Total applications | Job Applicant |
| `get_funnel` | Recruitment funnel | Job Applicant, Employee. Without read on Stage Log, a candidate counts by their current stage only |
| `get_applicant_sources` | Applicants by source | Job Applicant |
| `get_hire_sources` | Sources of hire | Job Applicant, Employee |
| `get_hires_by_department` | Hires by department | Job Applicant, Employee, Job Opening |
| `get_hiring_plan` | Hiring plan vs actual | Job Applicant, Employee, Job Opening. The plan needs Staffing Plan |
| `get_time_to_hire` | Average time to hire by department | Job Applicant, Employee, Job Opening |
| `get_job_pipeline` | Job pipeline | Job Applicant, Job Opening |

Filters:

- The period cards take `from_date` and `to_date`. The default is the last 30 days. The range can be at most 366 days. The change figures compare with the period of the same length just before it.
- The job table takes `search` (job title), `department`, `limit` (at most 100) and `offset`. They show open jobs now and do not use the date range.

Queries go through `frappe.get_list`, with `{"COUNT": "*"}` and `group_by` for counts, so the role permissions, user permissions and permission query conditions apply to each row. Do not use `frappe.get_all`, or `frappe.qb.from_`, which skip them.

When `get_list` cannot express a query (for example GROUP BY on DATE(creation)), build it with `frappe.qb.get_query(doctype, ..., ignore_permissions=False)` and extend it. That function adds the same permission conditions as `get_list`. Build every subquery the same way. The applications chart does this in `_applications_per_day`.

How each number is calculated:

| Number | Calculation |
|---|---|
| Hire (Joined) | An Employee whose `job_applicant` links to the Job Applicant, dated by the Employee's `date_of_joining`. HRMS sets the applicant and their offer to Accepted when that Employee is saved |
| Time to hire | Days from the Job Applicant `creation` to the Employee `date_of_joining` |
| Posted date of a job | `posted_on`, or `creation` when `posted_on` is empty. Filters use `posted_filters` (`next_hire/utils.py`), because Frappe compares an empty `posted_on` as the earliest date |
| Open jobs on a day | Posted on or before the day, with status Open or `closed_on` after the day |
| Funnel | One cohort: the applicants created in the period. The steps are Applied, each step of the Recruitment Funnel in its row order (Settings, Recruitment funnel, where the steps are dragged into order), and Joined. A candidate reaches a step when a Stage Log row moves them into one of its stages, or their current stage is one of them, and counts in every step up to the furthest one reached. Without funnel steps the API returns no steps and the card asks for them. No step can pass Applied |
| Source of an applicant | `source` when set (an employee referral sets it to Employee Referral). Otherwise `custom_nh_utm_source`, lowercased and trimmed, tagged "campaign". Otherwise "Not set". Each applicant counts in one source, so the shares add up to 100% |
| Hire rate (Sources of hire) | Of the applicants from a source created in the period, the share who joined. The hires and share columns count candidates who joined in the period |
| Job pipeline stage columns | Every Interview Stage, in the order they were added. A cell counts the job's active candidates whose `custom_nh_stage` is that stage now. The first 5 stages show until the user picks columns in Columns (`?pipeline_stages=`); clearing every stage keeps them cleared (`[]`). Hired is always last |
| Active candidate | Every Job Applicant status except the Closed statuses of Next Hire Settings |
| Hiring plan | The `vacancies` of each submitted Staffing Plan that overlaps the period (HRMS ignores drafts too), split evenly over the months from its From Date to its To Date, so a period can plan part of a hire. Planned, Remaining and each month's ratio show one decimal (4.5), not a rounded number. Actual: candidates who joined in the month |
| Open positions | `vacancies` of open jobs whose posted date is not in the future |
| Job table order | Newest posted date first. A page reads two bounded lists (jobs with and without `posted_on`, each limited to `offset + limit`), merges them and cuts the page. The total comes from two counts |
| Hires by department | At most 7 rows, ordered by open positions. The rest, and hires with no department, go into a last "Others" row |
| Empty source or department | Shows as "Not set" |

No endpoint reads every applicant in a range: there can be hundreds of thousands.
- Applications per week or month are one query grouped by day, covering this period and the previous one.
- The funnel starts from the Stage Log rows and current stages of the configured stages, and the hire rate from the Employees who joined from the period start up to today (a joining date still to come is not a hire yet), then keeps the applicants who applied in the period.
- The job table reads two bounded lists per page (see above).

Every field the Dashboard reads is a stock HRMS field, a standard Frappe column, or a Next Hire field. Read a field that Next Hire does not own only when it is stock, or behind `has_field`.

## Cards

- Each card is a component in `pages/dashboard/components/` and calls its API with `useDashboardCall`. The call starts when the card mounts. Put `v-if` on the card, not inside it, so a card the user cannot read makes no request.
- `useDashboardCall` creates `useCall` with `immediate: false`. Its own watcher on the endpoint and params calls `submit` when they change, so a card reloads when the date range, its filter or its search changes. Do not set `refetch: true` on that `useCall`: it would send a second request for every change.
- `useCachedCall` (`src/data/call.ts`) is stale while revalidate. Every change of the date range, a filter or a search sends a request. When the same params were loaded before, the card shows that answer at once and the fresh answer replaces it quietly, with no dimming. The cache is in memory only (at most 50 answers), because it holds HR numbers. Do not use `useCall`'s `cacheKey`: that writes to IndexedDB and does not key by params.
- Bind `DataState :loading` to `pending` (no data yet: the skeleton pulses) and `:refreshing` to `refreshing` (new params load while the old data shows: the content dims under a spinner and the card keeps its height). An empty or failed card pulses its skeleton while it refreshes.
- Do not bind `loading && !data` from `useCall`. `loading` is false for the tick before the first request, which flashes the empty state, and `useFetch` keeps the old `data` while a new request runs.
- `DataState` takes `error`. A failed call shows "Could not load this report" and the server message.
- Select items cannot have an empty value. `JobTableToolbar` uses `__all__` for "All departments" and sends no department to the API.

## Charts

The Dashboard charts copy the design board, so they are drawn with HTML and SVG in the card components, not with a chart library. They are not the frappe-ui charts (`frappe-ui/charts`): those draw their own header, so they cannot show the board's details (the number and change above the Total applications chart, the funnel's "% of all" column, the plan's stat tiles and the ratio under each month), and their echarts dependency grows the Dashboard chunk from about 100 kB to about 650 kB:

| Card | How it is drawn |
|---|---|
| Total application | `components/charts/TrendChart.vue` (shared with the Analytics pages): SVG lines (optional area fill), a tick column, grid lines, a hover guide and a tooltip |
| Recruitment funnel, Applicants by source, Sources of hire, Average time to hire | Bars made of `span` elements, with widths in percent |
| Hires by department | A `conic-gradient` ring with the total in the middle and a legend |
| Hiring plan vs actual | Bar pairs on a tick column, with the month and the actual/planned ratio under each pair |

Rules:

- Colors come from the frappe-ui tokens the board uses: `--chart-categorical-*`, `--chart-sequential-*`, `--surface-orange-6`, `--surface-pink-7` and `--surface-teal-7`. They change with dark mode. `SERIES_COLORS` in `data/chart.ts` (shared with the Analytics pages) holds the shared order. "Not set" and "Others" are gray.
- `niceTicks` gives the axis ticks. A step is never less than 1, because the dashboard counts people and days.
- In scoped CSS, write a half-step spacing key with brackets: `theme("spacing[2.5]")`. `theme("spacing.2.5")` reads `.5` as a nested key and gives an invalid value.
- The spacing scale has half steps only up to 19.5 and stops at 128. For a larger fixed size from the board, use scoped CSS with a comment.
- Keep `DataState` and the skeletons around each chart, so loading and empty cards look the same as on Home.
- `pages/dashboard/index.vue` imports `frappe-ui/charts` only for the `--chart-*` color tokens. No chart component is used. Without the import, the funnel and the violet bars have no color. `vite.config.ts` excludes `frappe-ui/charts` from `optimizeDeps`, the same as `frappe-ui/experimental`.
- The KPI tiles on Dashboard and Home are frappe-ui `NumberCard`s (`frappe-ui/charts`): title, number, change with its arrow and color, and the caption. While the numbers load, each card shows its own skeleton; a failed load shows "Could not load this number" with the error. The page makes the `get_summary` call and passes it to `KpiTiles`, so the header line says "updating" while it loads and "could not update" when it failed. A rise is green and a fall red, swapped for Avg. Time to Hire, where lower is better. Each card is given 0 while it loads and stays mounted, so it counts up to its number when the answer comes. No sparklines: they made the row cluttered. A tile with a list behind it is a link to that list, filtered: Open Jobs opens Jobs on Open (`OPEN_JOBS_ROUTE`), and Received Applications opens Candidates on All jobs (`?scope=all`) with Created On between the range's dates (`appliedRoute`), so the list counts the same candidates as the tile. A tile shows a light gray background on hover. Joined, Avg. Time to Hire and the acceptance rate have no list to open.
- The card title is semibold and the info icon shows a pointer, on Home and Dashboard (`SectionCard`). Both boards use a 600 weight title.
- The change line (`ChangeNote`) always shows. "—" means there is no number for the previous period. The caption is the board's copy: "vs last 30 days" (it follows the date range).
- A row in the Job pipeline table opens the Job page (`/jobs/:name`). Its first column reads Job Title, the Job Opening field label.
