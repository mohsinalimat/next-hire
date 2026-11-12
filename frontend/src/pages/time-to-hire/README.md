# Time to hire page

The Analytics board "Time to hire": how long it takes to go from application to hire. Route `/time-to-hire`, under Analytics. Rules that apply to every page are in [docs/architecture.md](../../../../docs/architecture.md) and [docs/frontend.md](../../../../docs/frontend.md).

## Filters and header

`components/analytics/AnalyticsHeader.vue`, the same on the three Analytics pages (Job pipeline, Candidate source, Time to hire), as on the boards: "Analytics / <page>" with Export (the page's main table as a CSV file) and Share (copies the link with its filters), then the title with what it shows and the period, and on the same line the period (30 days, 90 days, This year; `?period=`), All departments (`?department=`, the job's department) and All hiring managers (`?hiring_manager=`, any of the job's Hiring Managers). `data/analytics.ts` holds the filters and the types.

The numbers come from `next_hire/api/analytics.py`, one endpoint per page, read with the user's permissions. The cohort is the candidates of the matching jobs who applied in the period. A candidate reaches a stage when the Stage Log shows them entering it, or it is their stage now; the counts are a funnel, so reaching a later stage counts every stage before it. A hire is a candidate who joined (an Employee links to their application), as on the Dashboard. The targets are constants: time to hire 30 days and days open 45 (`TIME_TO_HIRE_TARGET_DAYS`, `TIME_TO_FILL_TARGET_DAYS`).

## Page

`analytics.get_time_to_hire(from_date, to_date, department, hiring_manager)`. The server keeps the result for 10 minutes per user and filters, so a change can take that long to show. Time to hire is the days from the application to joining; time to fill, from the job's posted date to joining.

- Tiles: Avg. and Median time to hire, Avg. time to fill (each against the period before; fewer days is green), Offer acceptance (accepted of the offers answered in the period) and Hires in period.
- Time to hire trend: the average and the median per week over the last 13 weeks, and the target as a flat line.
- Where the time goes: the average days the hires spent in each step of the Recruitment Funnel (Settings), then from their last stage move to joining ("Offer and joining"), as one bar of the whole and a row per step with its target (the sum of its stages' average time limits) and how far over or under.
- By department: the average time to hire per department against the target (`MeterBar`), the hires, and "+2d over" or "3d under"; the subtitle counts the departments over target. Export downloads this table.
- Slowest open roles: the 5 open jobs open longest, each with the stage most of its waiting candidates are in, the overdue count and the days open against the 45-day target; a click opens the job, and Job pipeline opens that page.

## Explanations

A "?" next to a label shows, on hover or focus, how its number is counted (`components/InfoTip.vue`). Labels that explain themselves (Open jobs, Applicants, Applied, Hires in period) have none. Keep the text in step with `api/analytics.py` when a calculation changes.
