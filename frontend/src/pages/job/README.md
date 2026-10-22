# Job page

What this page shows, the endpoints it calls and how its numbers are calculated. Rules that apply to every page are in [docs/architecture.md](../../../../docs/architecture.md) and [docs/frontend.md](../../../../docs/frontend.md).

Route: `/jobs/:name`, where `name` is the Job Opening name. Rows on Jobs, the Home jobs card, the Dashboard job tables and job results in search open it.

## API

`next_hire.api.jobs.get_job(name)` checks read permission on that Job Opening. It returns the job fields, the state (Open or Closed, as on Jobs), `priority`, `hiring_manager`, the days open, and `summary`. The description is HTML, cleaned on the server with `sanitize_html` before the page shows it.

| Number | Calculation | `null` when the user cannot read |
|---|---|---|
| Active candidates | Applicants of the job, every status except Accepted and Rejected | Job Applicant |
| New | Applicants of the job created within the New window of Next Hire Settings | Job Applicant |
| Openings filled | Applicants of the job with status Accepted, out of `vacancies` | Job Applicant |
| In interviews | Applicants with an Interview for the job that is Pending or Under Review | Interview |
| Interviews this week | Those interviews scheduled from today to 6 days ahead | Interview |
| Offers out | Submitted Job Offers awaiting a response, for applicants of the job | Job Offer |
| Days open | From the posted date to today, or to the closed date (same as Jobs) | — |

The job form (create and edit) is described in [docs/architecture.md](../../../../docs/architecture.md#job-form).

The Candidates tab calls `next_hire.api.candidates.get_stages` and `get_candidates` with `job`, the same endpoints as the Candidates page.

## Frontend

- Header: breadcrumbs (Jobs / job title); then, in this order: for an open job when Next Hire Settings has a careers site, Careers page (the job's post, `careers.url` from `get_job`, in a new tab) and Referral link (a dialog: Referred by, a user picker that starts on the current user, and the link, the post's address with `?<referral_parameter>=<Employee ID>` of that user's active Employee (`get_referrer` looks it up for another user), with Copy link; a user without an Employee gets no link and a note); Edit (opens the job form on Details, for users with write on Job Opening); a "…" menu with View in Candidates and Open in Desk; Add candidate (the Desk form for a new Job Applicant with the job filled in, for users who can create one).
- Title row: the job title, the state badge, then the department, the location, the employment type and "Opened <date> · N days open".
- Tabs (frappe-ui `Tabs`, `?tab=`): Candidates (`candidates`, the default), with the active count, Hiring plan and Posting. A panel is a flex box only while it is open (`data-[state=active]:flex`): a plain `flex` class overrides the `hidden` attribute of a closed panel, which then takes space.
- Candidates: the job's candidates by Job Applicant status, not by interview stage (stages show on the Candidate page). First the summary strip (frappe-ui `NumberCard`s; a tile the user cannot read is left out), then the job's candidates. The toolbar starts with View in Candidates, then List and Board (`?view=`, board by default), search (`?q=`), a Status menu with counts (`?status=`; "Active" is the default) and Sort (`?sort=`). The list is the shared `CandidatesTable` without the Role column. The board is the shared `CandidateBoard`: one column per status, drag or the Move menu to change it, without the job on each card. "View in Candidates" opens `/candidates?job=`.
- Hiring plan: three cards of stock fields. Openings and dates (openings, staffing plan with its planned openings, linked to the Staffing Plans page, posted, closes, days open or closed date), Role (designation, department, employment type, job type, location, company) and Budget (the salary range with the currency and `salary_per`). An empty field reads "Not set".
- Posting: the job description with the summary under the title, and Edit (the job form, open on its Description tab). Benefits follow the description. Beside it, the Assignment card (when the job has one: the days to send it, the instructions and the link) and the Application form card: the job's questions in order, each Required or Optional, with the headings in bold.
- Edit opens the shared job form (`components/jobs/JobFormDialog.vue`) for this job. After a save the page loads the job again.
- `?edit=<tab>` opens the form on a tab for users who can edit the job, then leaves the URL: `details`, `description`, `stages`, `application` or `assignment`, or the tab's name as shown (`?edit=application form`), in any case and with spaces, hyphens or underscores. Any other value opens Details.
- Not built: stage time limits and the Overdue filter, the Match column and sort, the Top matches strip, the careers page's publish state, and the Add candidate menu (upload, import, talent pool, referrals).
