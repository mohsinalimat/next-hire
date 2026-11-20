# Candidate source page

The Analytics board "Candidate source": which channels bring applicants, and which bring hires. Route `/candidate-source`, under Analytics. Rules that apply to every page are in [docs/architecture.md](../../../../docs/architecture.md) and [docs/frontend.md](../../../../docs/frontend.md).

## Filters and header

`components/analytics/AnalyticsHeader.vue`, the same on the three Analytics pages (Job pipeline, Candidate source, Time to hire), as on the boards: "Analytics / <page>" with Export (the page's main table as a CSV file) and Share (copies the link with its filters), then the title with what it shows and the period, and on the same line the period (30 days, 90 days, This year; `?period=`), All departments (`?department=`, the job's department) and All hiring managers (`?hiring_manager=`, any of the job's Hiring Managers). `data/analytics.ts` holds the filters and the types.

The numbers come from `next_hire/api/analytics.py`, one endpoint per page, read with the user's permissions. The cohort is the candidates of the matching jobs who applied in the period. A candidate reaches a stage when the Stage Log shows them entering it, or it is their stage now; the counts are a funnel, so reaching a later stage counts every stage before it. A hire is a candidate who joined (an Employee links to their application and its date of joining is today or earlier; a joining date still to come is not a hire yet), as on the Dashboard. The targets are constants: time to hire 30 days and days open 45 (`TIME_TO_HIRE_TARGET_DAYS`, `TIME_TO_FILL_TARGET_DAYS`).

## Page

`analytics.get_candidate_sources(from_date, to_date, department, hiring_manager)`. The server keeps the result for 10 minutes per user and filters, so a change can take that long to show. A candidate's source is their Source, else their UTM source (as on the Dashboard), else "Not set". The 5 largest sources show by name, the rest as Other; each source keeps one color on the page (Other and Not set in gray).

- Tiles: Applicants and Hires (with the change against the period before), Best hire rate (the source with the highest share of its applicants hired, among sources with 5 applicants or more), Avg. match (the resume match of the applicants) and Fastest source (the lowest average time to hire). The board's cost tiles and column are left out: Next Hire records no cost per source.
- Applicants and hires by source: two bars of 100%, each source's share of applicants and of hires, then a row per source with both shares and the gap in points (green when a source brings more hires than applicants), and a note on the source that does best.
- Applicants per week by source: a line per source over the last 12 weeks of the period (`components/charts/TrendChart.vue`).
- Source quality: per source the funnel (Applied, Screened: moved past the job's first stage, Interviewed: has an interview, Offered: has a submitted job offer, Hires; Interviewed and Offered show "—" for a role that cannot read Interview or Job Offer) and the outcome (Hire rate, Avg. match, Avg. time to hire), "Best" on the best value of each outcome (not on a Hire rate or Avg. match of 0), and a total row. Export downloads this table.

## Explanations

A "?" next to a label shows, on hover or focus, how its number is counted (`components/InfoTip.vue`). Labels that explain themselves (Open jobs, Applicants, Applied, Hires in period) have none. Keep the text in step with `api/analytics.py` when a calculation changes.
