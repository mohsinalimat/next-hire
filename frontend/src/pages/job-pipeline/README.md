# Job pipeline page

The Analytics board "Job pipeline": how candidates move through every open job. Route `/job-pipeline`, under Analytics. Rules that apply to every page are in [docs/architecture.md](../../../../docs/architecture.md) and [docs/frontend.md](../../../../docs/frontend.md).

## Filters and header

`components/analytics/AnalyticsHeader.vue`, the same on the three Analytics pages (Job pipeline, Candidate source, Time to hire), as on the boards: "Analytics / <page>" with Export (the page's main table as a CSV file) and Share (copies the link with its filters), then the title with what it shows and the period, and on the same line the period (30 days, 90 days, This year; `?period=`), All departments (`?department=`, the job's department) and All hiring managers (`?hiring_manager=`, any of the job's Hiring Managers). `data/analytics.ts` holds the filters and the types.

The numbers come from `next_hire/api/analytics.py`, one endpoint per page, read with the user's permissions. The cohort is the candidates of the matching jobs who applied in the period. A candidate reaches a stage when the Stage Log shows them entering it, or it is their stage now; the counts are a funnel, so reaching a later stage counts every stage before it. A hire is a candidate who joined (an Employee links to their application and its date of joining is today or earlier; a joining date still to come is not a hire yet), as on the Dashboard. The targets are constants: time to hire 30 days and days open 45 (`TIME_TO_HIRE_TARGET_DAYS`, `TIME_TO_FILL_TARGET_DAYS`).

## Page

`analytics.get_job_pipeline(from_date, to_date, department, hiring_manager)`. The server keeps the result for 10 minutes per user and filters, so a change can take that long to show.

- Tiles: Open jobs (and how many were posted in the last 30 days), Active candidates (in the process now, and how many applied in the period), Avg. days open (against the target), Overdue candidates (past their stage's time limit) and Offers out (submitted offers of the period, not drafts or cancelled ones, as Home and the Job page count them, and how many wait for an answer; a dash with "Not available to you" when the user cannot read Job Offer). Job Offer links only the candidate, so offers are matched to jobs through their candidates.
- Pipeline by stage: Applied, every stage the open jobs use (in the Interview Stage order) and Hired, each with its bar and the conversion from the step before; across jobs a candidate counts for every stage up to the furthest one they reached, so it only goes down. Under it, the biggest drop.
- Days in stage vs time limit: the average days candidates stay in each stage (from entering it to their next move, or to now for the stage they are in) against the average time limit of the jobs' stage (`MeterBar`: blue within the limit, red over, a mark at the limit), with "+1.8d over" or "ok".
- Pipeline by job: each open job (department and hiring managers under the title; a click opens the job), Applied, the candidates who reached each of its stages ("—" for a stage the job does not have), Hired, Days open (red past the target), Overdue and Health: Stalled (candidates wait and nobody moved for 14 days), At risk (someone is overdue, or the job is open past the target) or On track. The last row totals the open jobs. The table scrolls in its own box (at most 36rem high), with the header row and the totals row pinned. Export downloads this table. A "—" cell is empty in the file.

## Explanations

A "?" next to a label shows, on hover or focus, how its number is counted (`components/InfoTip.vue`). Labels that explain themselves (Open jobs, Applicants, Applied, Hires in period) have none. Keep the text in step with `api/analytics.py` when a calculation changes.
