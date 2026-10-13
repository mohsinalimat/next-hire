# Performance

Rules that keep the pages fast on a site with hundreds of thousands of applicants. Follow them for every new endpoint, list, menu and card.

## Server

### Never read an unbounded list

- Every list endpoint takes `limit` and `offset`, capped by `page_size` (`MAX_PAGE_ROWS`, 100) in `next_hire/utils.py`.
- Sort and page in the database, not in Python. A sort on a computed value (for example the days a job has been open) is an expression in `ORDER BY`, built from `frappe.qb.get_query(..., ignore_permissions=False)`; see `_page` in `api/jobs.py`. End every sort on `name`, so pages never repeat or skip a row. The total is a separate `COUNT`.
- A read that still must sort in Python has an explicit cap and a comment, for example `MAX_REVIEW_INTERVIEWS` (500) in `api/home.py`.
- No endpoint reads every applicant in a range. The Dashboard funnel and hire rate start from the interviews and offers, which are far fewer, and then keep the applicants who applied in the period, in chunks of `IN_FILTER_CHUNK` names.

### Pickers and menus: the top few and a search

A menu that lists records (jobs, sources, users) does not load them all:

- It returns at most 10 to 20 records, ordered by a cheap column (for example the newest posted first).
- A search on the server finds the others. The frontend sends it after a debounce.
- The selected record is always included, so the picker can show its label.
- Counts shown beside the records are read only for the listed records, in one grouped query.
- The total, if shown, is one `COUNT`.

Example: the Candidates job menu, `get_job_options` in `api/candidates.py`. Do not rank by a count over every record (for example "jobs with the most candidates"): that is the full scan this rule avoids.

### Grouped queries, not one query per row

- Counts use `frappe.get_list` with `{"COUNT": "*"}` and `group_by` (`count`, `count_by` in `utils.py`). One query for all rows of a page, never one per row.
- Data for the rows of a page (next steps, owners, applicant counts per job) is read for those rows only, with `["name", "in", names]`.
- For a GROUP BY on an expression, such as `DATE(creation)`, build the query with `frappe.qb.get_query(..., ignore_permissions=False)`. It keeps the permission conditions.

### One endpoint per thing that changes on its own

- The Dashboard has one endpoint per card, so one card's filter reloads only that card.
- Data that does not depend on a filter is not in the same endpoint as data that does. The Candidates job menu has its own endpoint, so a search or a filter does not recount every job.

## Frontend

### Load more page by page

`usePagedCall` (`src/data/paged.ts`) loads the first page, then each "Load More" or "Show more" asks only for the next page with `offset`. Never grow a single request's `limit`: the server caps it at 100.

### Cache and refresh

- `useCachedCall` (`src/data/call.ts`) shows the last answer for the same params at once and refreshes it in the background (stale while revalidate). The cache is in memory, at most 50 answers.
- A watcher that sends a request watches a string or another plain value, never a new array or object. Those count as a change on every run, so every URL change would send the request again.
- Search inputs wait 250 to 300 ms after typing before they send a request.
- URL writes in the same tick are merged into one `router.replace` (`src/data/query.ts`).

### Render only what is needed

- A card that the user cannot read is not rendered, so it sends no request.
- Charts on the Dashboard are HTML and SVG, not a chart library, to keep the page small.

## Measure

Test a new endpoint on a site with hundreds of thousands of applicants, and time it with `bench --site <site> execute` before you ship it. Most endpoints should answer in under 0.3 s. The slowest today count applicants across all open jobs: the Jobs page summary and the Dashboard job tables.
