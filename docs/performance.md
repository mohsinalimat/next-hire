# Performance

Rules that keep the pages fast on a site with hundreds of thousands of applicants. Follow them for every new endpoint, list, menu and card.

## Server

### Never read an unbounded list

- Every list endpoint takes `limit` and `offset`, capped by `page_size` (`MAX_PAGE_ROWS`, 100) in `next_hire/utils.py`. The Jobs and Candidates lists, whose footer offers 20, 100, 500 and 2500 rows like the Desk list view, allow up to `MAX_LIST_ROWS` (2500).
- Sort and page in the database, not in Python. A sort on a computed value (for example the days a job has been open) is an expression in `ORDER BY`, built from `frappe.qb.get_query(..., ignore_permissions=False)`; see `_page` in `api/jobs.py`. End every sort on `name`, so pages never repeat or skip a row.
- A list endpoint returns no total. It reads `limit + 1` rows and returns `has_more` (`paged` in `utils.py`), so "Load More" needs no `COUNT`.
- A read that still must sort in Python has an explicit cap and a comment, for example `MAX_REVIEW_INTERVIEWS` (500) in `api/home.py`.
- No endpoint reads every applicant in a range. The Dashboard funnel and hire rate start from the interviews and offers, which are far fewer, and then keep the applicants who applied in the period, in chunks of `IN_FILTER_CHUNK` names.

### Pickers and menus: the top few and a search

A menu that lists records (jobs, sources, users) does not load them all:

- It returns at most 10 to 20 records, ordered by a cheap column (for example the newest posted first).
- A search on the server finds the others. The frontend sends it after a debounce.
- The selected record is always included, so the picker can show its label.
- Filters and menus show no counts. A count beside a menu item repeats a number the page already shows and costs a query on every open.
- Counts shown beside the records are read only for the listed records, in one grouped query.
- The total, if shown, is one `COUNT`.

Example: the Candidates job menu, `get_job_options` in `api/candidates.py`. Do not rank by a count over every record (for example "jobs with the most candidates"): that is the full scan this rule avoids.

### Counts come after the rows

A `COUNT` reads every matching row, so on a big table it is the slowest part of a list. Like the Desk list view:

- The count under a list is its own endpoint, for example `get_candidates_count` and `get_jobs_count`. It takes the list's filters and calls `list_count` in `utils.py`.
- `list_count` stops at 1000 rows (`COUNT_LIMIT`), with a `COUNT` over a `LIMIT 1001` subquery. The footer then shows "1000+". A click asks again with `exact`, which counts every row and gives up after 5 seconds on MariaDB (`COUNT_TIMEOUT`).
- The page sends the count only after the first page of rows has loaded, and only when that page says `has_more`. A list on one page needs no count.
- A slow number in a page subtitle is its own endpoint too, and the page asks for it after the list has loaded: the candidate totals of the Jobs page (`get_candidate_totals`) and the stage counts of the Candidates list (`get_stages`). The fast part of the subtitle (`get_summary`) still loads at once.

### Grouped queries, not one query per row

- Counts use `frappe.get_list` with `{"COUNT": "*"}` and `group_by` (`count`, `count_by` in `utils.py`). One query for all rows of a page, never one per row.
- Data for the rows of a page (next steps, owners, applicant counts per job) is read for those rows only, with `["name", "in", names]`.
- For a GROUP BY on an expression, such as `DATE(creation)`, build the query with `frappe.qb.get_query(..., ignore_permissions=False)`. It keeps the permission conditions.

### Subqueries for "the rows of open jobs"

Filter applicants of open jobs with `in_open_jobs` (`utils.py`): `job_title IN (SELECT name FROM tabJob Opening WHERE status = 'Open')`, built with the permission conditions of Job Opening. The job names never travel to Python, and the list query has no join. Frappe takes the filter as one item of a filter list. Do not pass a query builder object as the value of a `["field", "in", value]` filter: Frappe reads it as a list and runs out of memory.

Data shown beside the rows of a page (a job's title on a candidate row) is read for those rows only, not joined into the list query; see `_job_titles` in `api/candidates.py`.

### Indexes

`INDEXES` in `setup.py` lists the indexes Next Hire adds to HRMS tables that grow with the applicants. Next Hire's own custom fields set `search_index` in their definition instead: `custom_nh_stage`, and `custom_nh_rejection_reason` for the talent pool's silver medalists. `after_install` and `after_migrate` add those missing. A one-field index is also set as the field's Search Index (a Property Setter), because a schema sync drops an index on a field that is not marked so.

| Table | Index | For |
|---|---|---|
| Job Applicant | `job_title, status` | Candidates per job and status: the Jobs table, the stage counts, the subtitles |
| Job Applicant | `job_title, creation` | New and last application per job |
| Job Applicant | `employee_referral` | The talent pool leaves out referrals that already have an application |
| Interview | `job_applicant`, `job_opening`, `scheduled_on` | Next steps, interview counts per job, the schedule |
| Interview Feedback | `interview`, `job_applicant` | Feedback of an interview or a candidate |

Job Offer has no index on `job_applicant`: few candidates get an offer, so the table stays small.

Add an index only for a query that runs on every page load, and check with `EXPLAIN` that the database uses it. An index the database does not pick, or picks only for the first page, costs every insert and helps nothing.

### One endpoint per thing that changes on its own

- The Dashboard has one endpoint per card, so one card's filter reloads only that card.
- Data that does not depend on a filter is not in the same endpoint as data that does. The Candidates job menu has its own endpoint, so a search or a filter does not reload it.

## Frontend

### Load more page by page

`usePagedCall` (`src/data/paged.ts`) loads the first page, then each "Load More" or "Show more" asks only for the next page with `offset`. Never grow a single request's `limit`: the server caps it at 100, or 2500 for the Jobs and Candidates lists. `hasMore` comes from the last page's `has_more`. The one exception: a list opened again reads the rows it had loaded past the first page in one call, up to that cap.

`useListCount` (same file) calls a count endpoint once the list has loaded and has more than one page. `TableFooter` shows its answer: "20 of 115", or "20 of 1000+" with a button for the exact count.

`useCachedCall` takes an `enabled` function. While it returns false nothing is sent: use it to load a slow number after the list.

### Cache and refresh

- `useCachedCall` (`src/data/call.ts`) shows the last answer for the same params at once and refreshes it in the background (stale while revalidate). The cache is in memory, at most 50 answers.
- The Analytics endpoints (`api/analytics.py`) keep their result in Redis for 10 minutes per user and filters (Frappe's `redis_cache`). The read check (`requires_read`) runs before the cache on every call.
- A watcher that sends a request watches a string or another plain value, never a new array or object. Those count as a change on every run, so every URL change would send the request again.
- Search inputs wait 250 to 300 ms after typing before they send a request.
- URL writes in the same tick are merged into one `router.replace` (`src/data/query.ts`).

### Render only what is needed

- A card that the user cannot read is not rendered, so it sends no request.
- A long list mounts only the rows near the visible part: pass `rowHeight` to `DataTable`, which turns on frappe-ui's virtual `ListRows`. Jobs (56 px) and Candidates (48 px) use it. Without it, 2500 more rows blocked the page for over a second and the Load More spinner froze; with it, only about 20 rows mount.
- Charts on the Dashboard are HTML and SVG, not a chart library, to keep the page small.

## Measure

Test a new endpoint on a site with hundreds of thousands of applicants, and time it with `bench --site <site> execute` before you ship it. Most endpoints should answer in under 0.3 s. The slowest today are the Candidates list for all open jobs (about 0.15 s with a million applicants, as the database sorts the applicants of every open job) and the Dashboard job tables.
