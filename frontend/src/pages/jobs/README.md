# Jobs page

What this page shows, the endpoints it calls and how its numbers are calculated. Rules that apply to every page are in [docs/architecture.md](../../../../docs/architecture.md) and [docs/frontend.md](../../../../docs/frontend.md).

## API

`next_hire/api/jobs.py`. Both endpoints check read permission on Job Opening. The candidate numbers of a row are `null` when the user cannot read Job Applicant, Interview or Job Offer.

A job's state comes from stock fields:

| State | Filter |
|---|---|
| Published | status Open, Publish on website set |
| Not published | status Open, Publish on website not set |
| Closed | status Closed |
| `open` (Home only) | status Open |

| Number | Calculation |
|---|---|
| Openings | `vacancies` |
| Filled | Applicants of the job with status Accepted |
| Pipeline | Applicants per status, for every status except Accepted and Rejected, in the order of the status options. A status that a site adds gets its own segment |
| New | Applicants of the job created in the last 7 days |
| Days open | From the posted date to today. For a closed job, to `closed_on`, or to the last change when `closed_on` is empty |
| Last activity | The later of the job's last change and its newest application |
| Application, Interview, Offer (Home) | Applicants, applicants with an interview that is not cancelled, offers that are not cancelled (Job Offer → Job Applicant → Job Opening) |

`get_jobs` sorts and pages in SQL (days open, newest, title) and returns at most 100 jobs per request. The sort keys are the values shown in each row: days open and the posted date use the created date when `posted_on` is empty. Every sort ends on `name`, so pages never repeat or skip a job. The total is a separate `COUNT`. Candidate numbers are read only for the jobs on the page, in grouped queries.

## Frontend

- Header as on the board: the title and totals on the left; search, department, Filter, the status menu and Sort on the right, on one row from `lg` up. The status menu (frappe-ui `Combobox`, no search) offers All jobs, Published, Not published and Closed with their dot and count, and is in the URL (`?state=`). The pipeline legend is above the table.
- Toolbar: the pipeline legend, search, department (frappe-ui `Select`), sort (days open, newest, title).
- Columns: Job, Status, Openings, Pipeline, New, Days open, Last activity, actions. Days open is amber from 30 days and red from 60.
- Hovering or focusing a pipeline bar (pointer cursor) opens a frappe-ui `HoverCard`: the job name, the active count, one stacked bar, then each stage that has candidates with its color, count and share. Stages with none are listed in one line at the bottom. The bar's `aria-label` lists the same counts, because touch screens and screen readers may not open the card.
- A row opens Candidates for that job (`/candidates?job=`).
- Not built, because Job Opening has no such fields: Hiring team, Urgent, Pending approval, row selection.
