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

- Header: breadcrumbs (Jobs / job title); then, in this order: for an open job when Next Hire Settings has a careers site, Careers page (the job's post, `careers.url` from `get_job`, in a new tab); Edit (opens the job form on Details, for users with write on Job Opening); a "…" menu with Copy my referral link (for an open job with a careers site and referral parameter, for anyone who can open the job: the post with `?<referral_parameter>=<the user's Employee ID>`; a user without an active Employee gets a message instead), View in Candidates and Open in Desk; Add candidate (for users who can create a Job Applicant; disabled for a job that is not open): the shared menu `components/candidates/add/AddCandidateMenu.vue`, see [Adding candidates](#adding-candidates). After an add, every list on screen reloads (`refreshAll`).
- Title row: the job title, the state badge, then the department, the location, the employment type and "Opened <date> · N days open".
- Tabs (frappe-ui `Tabs`, `?tab=`): Candidates (`candidates`, the default), with the active count, Hiring plan and Posting. A panel is a flex box only while it is open (`data-[state=active]:flex`): a plain `flex` class overrides the `hidden` attribute of a closed panel, which then takes space.
- Candidates: the job's candidates by Job Applicant status, not by interview stage (stages show on the Candidate page). First the summary strip (frappe-ui `NumberCard`s; a tile the user cannot read is left out), then the job's candidates. The toolbar starts with View in Candidates, then List and Board (`?view=`, board by default), search (`?q=`), a Status menu with counts (`?status=`; "Active" is the default) and Sort (`?sort=`). The list is the shared `CandidatesTable` without the Role column. The board is the shared `CandidateBoard`: one column per status, drag or the Move menu to change it, without the job on each card. "View in Candidates" opens `/candidates?job=`.
- Hiring plan: three cards of stock fields. Openings and dates (openings, staffing plan with its planned openings, linked to the Staffing Plans page, posted, closes, days open or closed date), Role (designation, department, employment type, job type, location, company) and Budget (the salary range with the currency and `salary_per`). An empty field reads "Not set".
- Posting: the job description with the summary under the title, and Edit (the job form, open on its Description tab). Benefits follow the description. Beside it, the Assignment card (when the job has one: the days to send it, the instructions and the link) and the Application form card: the job's questions in order, each Required or Optional, with the headings in bold.
- Edit opens the shared job form (`components/jobs/JobFormDialog.vue`) for this job. After a save the page loads the job again.
- `?edit=<tab>` opens the form on a tab for users who can edit the job, then leaves the URL: `details`, `description`, `stages`, `application` or `assignment`, or the tab's name as shown (`?edit=application form`), in any case and with spaces, hyphens or underscores. Any other value opens Details.
- Not built: stage time limits and the Overdue filter, the Match column and sort, the Top matches strip, the careers page's publish state, the per-column "+" (with the stage columns of the pipeline), Slack for referral requests, and a referral bonus line (no field holds it).

## Adding candidates

`next_hire/api/sourcing.py`. Every flow adds through `add_candidates(job, rows, stage, source, owner, send_emails)`: one stock Job Applicant per row, so the stage, the Stage Log, the stage's Interview and the stage emails follow as for any new applicant. The page sends at most 25 rows per call (`addInBatches` in `data/sourcing.ts`) and shows the progress. A row whose email is already in the job is skipped; a row that fails (an invalid email, a site rule) is reported with its error, and the others still go in. `stage` defaults to the job's first stage, `designation` to the job's. `send_emails` sets the stage emails flag (`doc.flags.send_stage_emails`): "Send the <stage> stage emails" names the stage's candidate and team templates, and is off when the stage has none. Source is a Job Applicant Source; Employee Referral asks for the referring employee (Source Name) and Campaign for the campaign (`custom_nh_utm_campaign`). `owner` (Add a candidate, Import) is assigned each new candidate (ToDo): it is the Owner column and filter of the Candidates list. The hiring manager belongs to the job, not the candidate, so it is not asked. A job that is not open takes no new candidates: `add_candidates` refuses it, and so does `pipeline.validate_applicant` for any new Job Applicant; the Add candidate button is disabled. A resume the user uploaded is attached to its candidate. `get_add_context(job)` gives the dialogs the job's title, whether it is open, its stages and its careers post.

| Menu item | What it does |
|---|---|
| Add a candidate | First name, last name, email, phone, current title, current company, LinkedIn, then the stage, source and owner. A resume dropped first (`parse_resume`) fills the fields it finds and marks them "From the resume", with "check this" on guesses (the name, the phone); it says when the email is already in the job or applied before for other jobs, and lists the skills found. Save and add another keeps the stage, source and owner |
| Upload resumes | Up to 50 PDF or DOCX files, 10 MB each, read three at a time. Each row shows the name and email found; a resume without an email, or already in the job, cannot be added. No owner, as in the design |
| Import from spreadsheet | Upload a CSV or Excel file (`read_spreadsheet`, at most 500 rows; a template to download), match each column to a field (suggested from the header), then review: ready, duplicates (`check_duplicates`), missing email. The template has every column the import reads (name, email, phone, country, current title and company, LinkedIn, resume link, source, notes) and two example rows; Country and Source must match the site's records, or that row fails with the reason |
| Add from talent pool | `get_talent_pool`: past applicants of other jobs who were rejected or put on hold (from the latest 200 applications, one per email), silver medalists among them (they cleared an interview or got an offer), and pending Employee Referrals with no application yet. `add_from_pool` adds a past applicant as a new application with their details and resume, linked to the old one (`custom_nh_previous_application`), and a referral as the application of that Employee Referral with the referrer as Source Name |
| Copy application link | The job's post on the careers site |
| Ask the team for referrals | For an open job with a careers site and referral parameter, users with write on Job Opening. Departments (every active employee in them), "Also send to" employees outside them, and a message. `send_referral_request` emails each active Employee (their user, else company or personal email) the message and their own referral link, the post with `?<referral_parameter>=<Employee ID>`, so the careers site credits them. Someone asked about the job in the last day is skipped. At most 500 people. A comment on the job records it |

Without a job (the Candidates page with no job picked), the add dialogs ask for an open job, and the talent pool, links and referrals are left out.
