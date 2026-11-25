# Jobs page

What this page shows, the endpoints it calls and how its numbers are calculated. Rules that apply to every page are in [docs/architecture.md](../../../../docs/architecture.md) and [docs/frontend.md](../../../../docs/frontend.md).

## API

`next_hire/api/jobs.py`. The read endpoints check read permission on Job Opening. The candidate numbers of a row are `null` when the user cannot read Job Applicant, Interview or Job Offer.

A job's state is the stock Job Opening status: `open` or `closed`.

The subtitle has two parts. `get_summary` reads Job Opening only and loads at once: the jobs per state and the openings of open jobs. `get_candidate_totals` counts the applicants of all open jobs (filled and active), so the page asks for it after the jobs list has loaded, and shows a skeleton bar until then.

`set_state(names, state)` (POST) opens or closes up to 100 jobs. It saves each job as a document, so write permission, validation and hooks apply per job. It returns the jobs changed and, for the others, the error.

| Number | Calculation |
|---|---|
| Openings | `vacancies` |
| Filled | Applicants of the job with status Accepted |
| Applicant status | Applicants per status, for every status except the Closed statuses of Next Hire Settings, in the order of the status options. A status that a site adds gets its own segment |
| New | Applicants of the job created within the New window: `fresh_days` working days (Monday to Friday) of Next Hire Settings. With 1, Friday's applicants stay new until Monday |
| Hiring team | the hiring managers (`custom_nh_hiring_managers`, role manager), then the addresses in each stage's `team` (`custom_nh_stages`, in stage order), each once (role panel), with their User name and image. An address without a User shows as the address. The stage teams are on permission level 1 and are left out for a user who cannot read it. Read for the jobs on the page only |
| Priority | `custom_nh_priority`, a badge per level (Urgent red, High amber, Medium blue, Low gray); — when empty |
| Days open | From the date the job last opened (`custom_nh_opened_on`: set when the job is created and each time it is set back to Open; filled after migrate from the Version rows, else the posted date) to today. For a closed job, to `closed_on`, or to the last change when `closed_on` is empty |
| Last activity | The later of the job's last change and its newest application |
| Application, Interview, Offer (Home) | Applicants, applicants with an interview that is not cancelled, offers that are not cancelled (Job Offer → Job Applicant → Job Opening) |

`get_jobs` sorts and pages in SQL by `sort` (days_open, newest, title, openings, priority, last_updated; the page and the API default to last_updated, newest change first, like the Candidates list) in `order` (asc, desc). Priority sorts by rank (Urgent highest) and returns at most 100 jobs per request. The sort keys are the values shown in each row: days open counts from the opened date (else the posted date, else the created date), and last_updated sorts by Last activity, the later of the job's `modified` and its newest application. The newest application counts only for a user who can read Job Applicant, as in the column; the sort does not apply that user's permissions on Job Applicant, so a user limited to some applicants can see a job placed by an application they cannot see. `department` and `designation` take one value or a JSON list (the multi-select quick filters). Every sort ends on `name`, so pages never repeat or skip a job. It returns `has_more` and no total; `get_jobs_count` counts the same filters after the rows load (see [performance.md](../../../../docs/performance.md#counts-come-after-the-rows)). Candidate numbers are read only for the jobs on the page, in grouped queries.

## Frontend

- Header: the totals on the left (the page title is the breadcrumb only); Refresh, search, the department picker (5 departments, the rest by search), the status menu (frappe-ui `Combobox`: All jobs, Open, Closed with their dot, `?state=`), Filter and Sort on the right. The status legend is above the table.
- Filter menu: search and department as rows, then every visible field Desk's filter offers on Job Opening (hidden fields are left out) ([docs/frontend.md](../../../../docs/frontend.md#filters)). Its rows go to `get_jobs` and `get_jobs_count` as `conditions` and stay in the URL (`?filters=`).
- Columns: a checkbox, Job Title, Status, Priority, Openings, Applicant status, New, Days open, Hiring team, Last activity, actions. Their minimum widths add up to 62rem, so with the gaps and padding the table fits a 1160px box (a 1440px screen with the sidebar open) and the actions column stays on screen. Hiring team (as on the board) is an avatar stack of up to 3, then "+N": the hiring manager, then the people of the job's stages. Each avatar's tooltip and the cell's `aria-label` name the person and the role (manager or panel).
- Users with write or delete on Job Opening get a checkbox on each row and select-all in the header (`DataTable` `selectable`). With rows checked, a floating bar at the bottom center (`components/SelectionBar.vue`, like Frappe CRM's ListSelectBanner) shows the count, a "…" menu with Close and Open (the toast has Undo, which puts the changed jobs back; a job already in that state is not counted), Select all (the loaded rows) and clear. With delete on Job Opening the menu also has Delete. Delete (users with delete on Job Opening) opens `components/DeleteDialog.vue`, which says what goes and what is kept and asks first. One record goes through `frappe.client.delete`, so a refusal names what still links to it; several through Desk's `delete_items` in batches of 10 (`deleteRecords` in `data/records.ts`), and the ones kept stay selected with a toast naming them. Both check each record's permission and run its hooks. A job with candidates or a staffing plan row is kept. A new search, filter, status or sort clears the selection. The selection is not in the URL. Days open is amber from 30 days and red from 60.
- Hovering or focusing a status bar (pointer cursor) opens a frappe-ui `HoverCard`: the job name, the active count, one stacked bar, then each status that has candidates with its color, count and share. Statuses with none are listed in one line at the bottom. The bar's `aria-label` lists the same counts, because touch screens and screen readers may not open the card.
- Create job (users with create on Job Opening) opens the job form (see [docs/architecture.md](../../../../docs/architecture.md#job-form)). A new job opens its Job page.
- A click anywhere on a row opens the Job page (`/jobs/:name`), on the job type badge, the status bar and the hiring team avatars too (they sit above the row's link for their hover cards, so they open it on click; Ctrl or Cmd opens a new tab). Its "…" menu has View candidates (`/candidates?job=`) and Open in Desk.
- Statuses stay statuses on this page. Stages show on the Candidate page.

- Sort works like Desk (`components/SortControl.vue`): a button flips the direction, a menu picks the field, with the Desk labels. The URL keeps `sort`, and `order` only when the user flipped it (`data/sort.ts`). Days Open keeps open jobs first in both directions.
- The title follows the status menu: All jobs, Open jobs or Closed jobs. The toolbar has two multi-selects beside search: All departments and All designations (`?department=`, `?designation=`, JSON lists); the Filter menu lists Department with every other field.
