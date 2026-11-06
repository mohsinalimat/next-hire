# Architecture

## Layers

```
Vue app (/next-hire, frappe-ui)
  -> standard Frappe APIs       frappe.client.get_list, /api/resource (documents and lists)
  -> next_hire.api.*            custom APIs only where needed: dashboard.py, home.py, jobs.py, candidates.py, candidate.py, settings.py
    -> next_hire.utils           helpers more than one API uses: Period, counts, posted dates, statuses, users
      -> doctypes                Frappe, ERPNext, HRMS, next_hire
```

The Vue app reads documents and lists through the standard Frappe APIs, which apply the doctype permissions. A custom API exists only when the standard APIs cannot do the job, for example the Dashboard aggregates. Such an API does these steps:

1. Check `frappe.has_permission(doctype, "read", throw=True)`.
2. Limit the query to the rows the user can see.
3. Run grouped queries. Do not run one query per row.
4. Return a plain dict.

See [access-control.md](access-control.md).

Put an endpoint's queries and calculations in its own API file, below the endpoints. Move a helper to `next_hire/utils.py` only when a second API file needs it.

## Folders

| Path | Purpose |
|---|---|
| `next_hire/constants.py` | Shared constants: doctype names, `APP_DOCTYPES`, `ENTRY_DOCTYPES`, routes, the redirect status |
| `next_hire/www/next_hire.py` | Frappe page hook for `/next-hire`. Sends guests to login, checks app access, adds the boot data |
| `next_hire/api/dashboard.py` | Dashboard endpoints, one per card, with their queries. Each checks read permission on the doctypes its card counts. Helpers only the Dashboard uses are at the bottom |
| `next_hire/api/home.py` | Home endpoints, one per card. The jobs card calls `jobs.get_jobs` |
| `next_hire/api/jobs.py` | Jobs page endpoints: `get_summary` (tabs and openings), `get_candidate_totals` (filled and active candidates for the subtitle), `get_jobs` (one page of jobs) and `get_jobs_count`, both with the Filter menu's `conditions`. Job page: `get_job` (the job, its summary strip and `careers`: the job's post on the careers site, the referral parameter and the user's own Employee). Job form: `get_job_form`, `get_pipeline_template`, `update_job`, `create_job` |
| `next_hire/api/candidates.py` | Candidates page endpoints: `get_candidates` (list and board columns), `get_candidates_count` (the count under the list), `get_stages` (counts per stage for the header, the board columns and the Stage filter) `get_job_options` (the job menu). Bulk actions (POST, at most 200 candidates, each saved as a document, failures reported per candidate): `get_bulk_options` (the stages of the candidates' jobs with how many can move there and their Interview Types, and the statuses), `bulk_update` (status or stage; `emails_skipped` counts the stage moves whose emails could not go for want of an outgoing Email Account, shown as a warning) and `bulk_schedule` (move to an interview stage and give its Interview a date and times). The Job page uses `get_candidates` and `get_stages` too |
| `next_hire/api/evaluation.py` | The evaluation form and evaluations: `get_form`, `get_skills` and `get_questions` (the form editor's library), `save_form` (an Interview Type's skills and questions), `get_evaluation` (one interview: its form, the user's own evaluation, why they cannot submit, their other interviews waiting for an evaluation) and `submit_evaluation` (stock Interview Feedback from the questions the panelist asked, at least one, with a recommendation and a comment; a second one cancels and amends the first). See the Candidate page README |
| `next_hire/api/candidate.py` | Candidate page endpoints: `get_candidate` (profile, status history, the open offer and `can_create_offer`), `get_interviews` (interviews, panel, feedback, offers), `get_documents`, `get_activity` and `get_offer_defaults` (Create job offer) |
| `next_hire/utils.py` | Helpers more than one API uses: `Period` (the date range), `count`, `list_count`, `paged`, `in_open_jobs`, `count_by`, `posted_filters`, the date buckets, `check_read`, `page_size`, `posted_on`, `applicant_statuses`, `active_statuses`, `user_info`, `first_assignee`, `interview_panels`, `submitted_feedback`, and the Desk-style filters: `filter_fields` (the fields of a doctype Desk's list filter offers, by the rules of Frappe's `field_select.js`: standard fields, every field with a value including hidden ones, and child table fields as `Child Doctype.fieldname`; with operators by field type) and `field_filters` (checks the Filter menu's `[field, operator, value]` rows against them and turns them into filters) |
| `next_hire/api/staffing.py` | Staffing Plans page: `get_plans` (a page of stock Staffing Plans, latest period first, with their planned positions, designations, budget and the jobs that follow each) and `get_plans_count` |
| `next_hire/api/records.py` | The Setup pages' records: Branch, Skill, Designation, Interview Type, Interview Question, Interview Pipeline Template and Email Template (`RECORD_DOCTYPES`), and Staffing Plan (`FORM_DOCTYPES`; any other doctype is refused). `get_records` (a page, with the Desk filters in `conditions`, sorted by Last Updated On, Created On or ID, with the doctype's In List View fields as `columns`) and `get_records_count`; `get_record_form` (the fields Desk shows, from the doctype meta: label, type, options, required, show-when rules, child table columns with `in_list_view` and `columns_width`; fields other apps add included; `defaults` fills a new record's fields and table rows, as Create job offer does), `save_record` (sets only the fields the form shows and the user may change, then `insert` or `save`; `new_name` for a doctype that asks for a name), `submit_record` and `cancel_record`. A submitted or cancelled record is read only, and each Staffing Plan row's current employees and open jobs are filled on save, as Desk's form does. Staffing Plan rows show only the stock HRMS columns (`STOCK_ONLY_TABLES`): careers' own columns stay in the database and Desk (Blockers H-Q14). Delete uses `frappe.client.delete` |
| `next_hire/api/filters.py` | `get_filter_meta(doctype)`: the Filter menu's fields of a list page's doctype, with Desk's operators. See [frontend.md](frontend.md#filters) |
| `next_hire/api/candidates.py` top matches | `get_top_matches(job, limit)`: the Top matches strip of the Candidates page while scoring with AI is on (`enabled`): the job's active candidates with the highest match score (at most 12), each with the job's skills they have (the skills provider's `matched` and `missing`), the AI assessment's `reason` and the day it was scored; `total` is the job's active scored candidates. Without `job`, the open job whose scored candidate was modified last |
| `next_hire/api/candidates.py` reject | Reject (Candidate page and bulk): `get_rejection_options` (the Rejection Reasons, the default rejection email of Next Hire Settings, `can_email`, and, when the user may email the candidate, their email rendered and sanitized), `reject` (status Rejected, `custom_nh_rejection_reason`, and with `send_email` the reason's template or the default, rendered like a stage email). Each candidate runs in its own savepoint: a failed email undoes that candidate's rejection. A candidate already Rejected is skipped and gets no second email. It returns `changed`, `failed`, `skipped` and `emailed`. `flags.next_hire_rejection` tells other apps Next Hire handled the email. Bulk edit cannot set Rejected |
| `next_hire/integrations/frappe_appointment.py` | The optional frappe_appointment integration, active only when it is installed (`installed`): its Appointment Group and User Appointment Availability are the last Setup pages, listed only when it is installed (`app_doctypes`, under its own permissions); Interview Type's Scheduler Link picks an appointment group (`booking_page_options`); an Event hook (`link_booking`, `after_insert` and `on_update`) gives a booked Event the stock link to its Interview and the Interview its date and times, and deletes the Interview's other Events, so it keeps one; `link_existing_bookings` runs after each migrate and sets only the link, on the newest booked Event of each Interview that has none, leaving the Interview's times as they are. It never writes frappe_appointment's own fields |
| `next_hire/api/integrations.py` | The user's Google Calendar through Frappe's Google integration: `get_google` (whether the site's Google Settings are set up, and the user's own Google Calendar), `connect_google_calendar` and `google_callback` (Next Hire's own sign-in, back to the page it started on), `update_google_calendar` (what syncs), `sync_google_calendar`, `disconnect_google_calendar`, and `connected_calendars` (who has a signed-in calendar that pulls events, for free times). Google Settings are set up in Desk. |
| `next_hire/api/analytics.py` | The Analytics pages, one endpoint each: `get_job_pipeline`, `get_candidate_sources`, `get_time_to_hire`, with the period, departments and a hiring manager (any of the job's Hiring Managers). See each page's README |
| `next_hire/api/account.py` | The Account panels of Settings, for the signed-in user only: `get_profile` and `save_profile` (first and last name, phone, photo on their User), `get_notifications` and `save_notifications` (their Notification Settings) |
| `next_hire/api/settings.py` | Settings dialog: `get_settings` (with the stage count, not the stages, and the readable record types), `get_stages` (a page of Interview Stages, 20 by default, searched by name), `save_settings` (Next Hire Settings, and the HRMS interview and feedback reminders in HR Settings) and `save_funnel` |
| `next_hire/next_hire/doctype/` | Next Hire's own doctypes. See [Doctypes and custom fields](#doctypes-and-custom-fields) |
| `next_hire/custom_fields.json` | The custom fields on Frappe and HRMS doctypes |
| `next_hire/setup.py` | Reads `custom_fields.json` and adds its rules. `after_install` and `after_migrate` create or update the fields |
| `next_hire/referrals.py` | A Job Applicant created with Source Employee Referral and a referrer (Source Name, as a referral link sets it) gets an HRMS Employee Referral, filled from the application and linked as `employee_referral` (an earlier one for the same email is linked again). It stays a draft: anyone can name any employee in a link, so HR confirms the referral and submits it before the bonus counts. A referral that cannot be made is logged, never stopping the application |
| `next_hire/offer.py` | Job Offers from the Candidate page: `existing_offer` (the candidate's open offer for their job and designation, over every application of the same email to that job, excluding Rejected and Cancelled), `validate_job_offer` (Job Offer `before_validate`, so it runs ahead of HRMS's own check by email: refuses a second open offer for the same job and designation) and `offer_defaults` (what a new offer starts with: the candidate, the job's company, today, and the paperwork of the last submitted offer the user may read for that company and designation: term template and rows, terms and conditions rendered against the new offer, letter head, print heading) |
| `next_hire/pipeline.py` | Stages: validation, the Stage Log, the stage's Interview, stage emails, the `next_hire_stage_changed` hook, the Desk stage filter (`stage_query`) and the daily overdue reminder |
| `next_hire/resume.py` | Reads the resume, finds skills, and stores the match. Runs in the background. `resume_fields` reads the contact details and the name for Add candidate; apps add parsers through the `next_hire_resume_parsers` hook |
| `next_hire/api/sourcing.py` | Adding candidates and asking for referrals: `add_candidates` (the one path every add flow uses), `parse_resume`, `read_spreadsheet`, `check_duplicates`, `get_talent_pool`, `add_from_pool`, `count_referral_recipients`, `send_referral_request`. See the Job page README, Adding candidates |
| `next_hire/matching.py` | The match score from the `next_hire_match_providers` hook, and the stock `skill_match` provider |
| `next_hire/resume_check.py` | What a resume hides or says to an AI: white, tiny, off-page or invisible text in a PDF (read from the page's drawing instructions), hidden, white or tiny runs in a DOCX, invisible characters, and words aimed at an AI in any text (the cover letter too). `clean_text` takes the flagged passages out of what the model gets. See [Resume and match](#resume-and-match) |
| `next_hire/ai.py` | Scoring with AI, the `ai_match` provider: a language model scores how well the candidate fits the job. Off until it is turned on in Settings, Match scoring. See [Resume and match](#resume-and-match) |
| `next_hire/api/scoring.py` | Settings, Match scoring: `get_scoring` (the settings, whether an API key is saved, never the key, the fields that may be sent, and the model calls today with the day's limit), `save_scoring` (an empty key keeps the saved one; a new provider or API address without a new key removes it) and `test_scoring` (one short request to the API, for System Managers only, since the server calls whatever address is typed; `NextHireSettings.validate_api_change` lets only a System Manager change the provider or the API address, from Desk or the app) |
| `next_hire/settings.py` | `get_settings`, `fresh_since` (the start of the New window) and `careers_job_url` (a job's post on the careers site of Next Hire Settings) |
| `next_hire/email.py` | `send_template`: sends an Email Template as a Communication on a document. The account an email goes out from: Frappe picks it by the sender's address, so every email Next Hire sends passes a sender: the template's (`next_hire_email_options`), else the Outgoing Email Account of Next Hire Settings (`default_sender`), else none, which Frappe fills with the site's default outgoing account. `outgoing_accounts` and `preferred_sender` feed the From picker of Send email |
| `next_hire/feedback.py` | Interview feedback emails. Feedback alert (Interview Feedback `on_submit`, in the background; an amended feedback sends nothing; off with Next Hire Settings' `feedback_alerts`): once the whole panel is in, one email to the candidate's owner (first assignee, else the job's hiring managers) with each interviewer's recommendation, asking them to mark the interview Cleared or Rejected; it links to the candidate in Next Hire. One email per interview: earlier submits send nothing; the jobs of one interview run one at a time (the Interview row is locked) and the sent alert is noted on the interview's timeline (`ALERT_NOTE`), so when the last two submit at once only the first job sends it. No in-app notification: Next Hire has none yet. Feedback reminder (`send_feedback_reminders`, hourly; on with HR Settings' Send Interview Feedback Reminder): HR Settings' feedback reminder template to each interviewer without feedback on a Pending interview that ended at least an hour ago (`REMIND_AFTER`) and was held in the last 5 days (`REMIND_DAYS`), at most once a day each, a Remind click included (`utils.reminded_recently`); each send runs in a savepoint, so a failed one leaves no record and is tried again on the next run. HRMS's own daily reminder covers only Under Review interviews, which nothing sets by itself |
| `next_hire/public/js/` | Desk form scripts: the Stage field lists only the job's stages |
| `next_hire/tests/` | Integration tests |
| `frontend/src/constants.ts` | Frontend copy of the constants: `DocType`, `APP_ROUTE`, `LOGIN_ROUTE`, `GUEST` |
| `frontend/src/data/boot.ts` | Reads the boot data: user, time zone, `canRead`, `canWrite`, `canCreate`, `canReadAll` |
| `frontend/src/data/call.ts` | `useCachedCall`: calls a whitelisted method again when its params change, stale while revalidate, with `reload()`; calls with the same params share a newer answer. `refreshAll()` refetches every call on screen after a setting or Setup record changes. Every page uses it |
| `frontend/src/data/format.ts` | Date, time and plural labels for Home, Jobs and Candidates, and `siteNow` / `siteToday`: now and today on the site's clock |
| `frontend/src/data/desk.ts` | `deskUrl(doctype, name?)`: the Desk form of a document, or its new form |
| `frontend/src/data/jobs.ts` | `useJobsCall`, the job types and `jobRoute`. Home, Jobs and the Dashboard use them |
| `frontend/src/data/candidates.ts` | `useCandidatesCall`, the candidate list types, the Filter menu fields, the sorts and `candidateRoute`. Candidates, Job and search use them |
| `frontend/src/data/applicant.ts` | `setApplicantStatus`, `setApplicantStage` (through `frappe.client.set_value`) and `ratingStars` |
| `frontend/src/data/filters.ts` | The Filter menu of every list page: `useFilterMeta` (the doctype's fields from `get_filter_meta`), `useFilterConditions` (the menu's rows in the URL as `filters`), `useFilterRows` (a page's quick filters as menu rows), Desk's operator labels and timespans |
| `frontend/src/components/FilterMenu.vue` | The Filter menu. `LinkMultiSelect.vue` picks the values of "In" and "Not In" on a Link |
| `frontend/src/components/DebouncedInput.vue`, `frontend/src/data/debounce.ts` | Every search box and text filter: `DebouncedInput` writes its value 300 ms after the last key; `useDebounced` does the same for a combobox's typed query |
| `frontend/src/data/records.ts` | The record form: `useRecordForm`, `useRecordEditor` (values, changes, Desk's show, required and read-only rules, missing fields) and `ruleHolds`. `components/settings/RecordFormBody.vue` draws the fields; Settings and the Staffing Plan dialog use them |
| `frontend/src/data/staffing.ts` | The Staffing Plans list types, the plan states and `planRoute` |
| `frontend/src/data/settings.ts` | `useSettings`, `useStages` (paged, searched) and `saveSetting` for the Settings dialog |
| `frontend/src/components/settings/` | The Settings dialog (`AppSettings`, frappe-ui `SettingsDialog`): General, Hiring stages, Recruitment funnel, Match scoring and Integrations panels, with the shared `SettingsPage`, `SettingsSection`, `SettingsField` and `SettingsFooter`. The sidebar Settings item opens it for every user; Integrations is open to all; the other panels need read on Next Hire Settings |
| `frontend/src/components/SelectionBar.vue` | The floating bar of a list with checked rows: count, a "…" menu of bulk actions, Select all, clear. Jobs and Candidates use it |
| `frontend/src/components/LinkCombobox.vue` | Picks one record of a doctype, like a Desk Link field. It uses the Desk link search (`frappe.desk.search.search_link`), which needs only the select permission and applies the doctype's own query. For User it uses `next_hire.api.people.search_users` (select permission on User; enabled desk users with their image and the designation of their active Employee; with `userRole`, only users who have that role; with `hiringFirst`, the holders of an HRMS hiring role, HR Manager, HR User or Interviewer, first, as the interviewer pickers ask) and shows avatars with the designation, else the email, under the name. It loads the first 10 records when the menu first opens, searches the rest on the server, and remembers each option's label, so a value picked from a search keeps its label |
| `frontend/src/pages/home/` | Home page: `index.vue`, one component per card, `utils/api.ts` (types, `useHomeCall`) |
| `frontend/src/pages/jobs/` | Jobs page: `index.vue`, `StatusBar`, `utils/statuses.ts` (segment colors, days-open limits) |
| `frontend/src/pages/job/` | Job page: `index.vue`, the summary strip and one component per tab, `utils/api.ts` (types, salary range) |
| `frontend/src/pages/candidates/` | Candidates page: `index.vue`, the job menu and the bulk dialogs (`BulkEditDialog`, `BulkScheduleDialog`). The list, board and Filter menu are shared |
| `frontend/src/pages/calendar/` | Calendar page: `index.vue`, one component per view, the side panel, the people menu, Schedule interview, Reschedule and Cancel, `utils/api.ts` (types, calls), `utils/dates.ts` (view ranges, event layout) and `utils/slots.ts` (free times) |
| `frontend/src/pages/setup/` | The other Setup pages, one component for every doctype of `SETUP_PAGES` (`data/setup.ts`) |
| `frontend/src/components/setup/RecordDialog.vue` | The create and edit dialog of every Setup page: the record form, Save, Delete, and Submit and Cancel for a submittable doctype |
| `frontend/src/pages/candidate/` | Candidate page: `index.vue`, the profile column, the candidate journey, one component per tab, the email dialog, `utils/api.ts` (types, `useCandidateCall`) |
| `frontend/src/components/candidates/` | The candidate list (`CandidatesTable`), the board (`CandidateBoard`, which moves cards, and `BoardColumn`) and `NextStep`. Candidates and Job use them |
| `frontend/src/components/jobs/` | The job form: `JobFormDialog` (create and edit) and `StagesEditor`. Jobs, Job and the Home jobs card open it through `useJobFormDialog` (`data/jobForm.ts`), which loads it on first use |
| `frontend/src/components/ConfirmSend.vue` | Asks before an action emails someone (Nudge, Remind): who gets which email, Cancel or Send reminder. The dialog stays open on an error. Home and Calendar use it |
| `frontend/src/components/AvatarStack.vue` | Overlapping avatars with a "+N" bubble, and a green check for a person who accepted the invite. Home and Candidate use it |
| `frontend/src/components/MiniCalendar.vue` | Month calendar with a dot on days that have interviews. Home and Calendar use it |
| `frontend/src/data/typeColors.ts` | One color per interview round (the job's stage that uses the Interview Type), from its name. Home and Calendar use it |
| `frontend/src/data/integrations.ts` | `useGoogle`, `connectGoogleCalendar` (opens Google's consent page), `updateGoogleCalendar`, `syncGoogleCalendar`, `disconnectGoogleCalendar`, the Desk links, `googleResult` (how the last sign-in ended; `AppSidebar` reads `?google=` on any page and opens Integrations) |
| `frontend/src/data/scoring.ts` | `useScoring`, `saveScoring`, `testScoring` for Settings, Match scoring |
| `frontend/src/data/settingsDialog.ts` | The Settings dialog's open state and panel: `openSettings(tab)` opens it at a panel from any page |
| `frontend/src/data/interviews.ts` | Where an interview opens (`interviewRoute`: the Calendar's day view with its panel) and Schedule interview for a candidate (`scheduleRoute`) |
| `frontend/src/components/EmailDialog.vue` | Send an email to a candidate, logged on the Job Applicant, as Desk's composer: From (the outgoing accounts, `get_email_options`), To, Cc and Bcc as address chips, the subject with Use template (rendered for the candidate, `render_email_template`) and a rich text message. A reply fills the addresses the way Desk does, from the From account, and quotes the email it answers. The Candidate page and the Calendar use it |
| `frontend/src/components/EmailAddressPicker.vue` | Email addresses as chips with a search (`search_email_addresses`: the candidate, desk users, Contacts); a full address typed in is offered first. The email dialog's To, Cc and Bcc |
| `frontend/src/components/RichTextField.vue` | The rich text editor (frappe-ui's tiptap Editor with a fixed menu): the job form, the Setup record forms and the email dialog |
| `frontend/src/components/DataTable.vue` | Every data table: `frappe-ui/list` with a sticky header, resizable columns, a `#cell` slot, row links, optional row checkboxes (`selectable`, `v-model:selection`), and skeleton rows for loading and empty |
| `frontend/src/pages/dashboard/index.vue` | Dashboard page: date range, card layout, which cards the user can see |
| `frontend/src/pages/dashboard/components/` | One component per Dashboard card, plus the parts only the Dashboard uses (`TrendChart`, `ChangeNote`, `JobTableToolbar`). Each card owns its API call |
| `frontend/src/pages/dashboard/utils/` | Dashboard-only helpers: `api.ts` (response types, `useDashboardCall`, `canReadAll`, `periodFromDays`), `format.ts` (labels, days, months), `chart.ts` (colors, axis ticks) |
| `frontend/src/data/status.ts` | `statusTheme(doctype, status)`: the badge color for each stock HRMS status |
| `frontend/src/components/StatusBadge.vue` | Status badge with the shared colors. Use it wherever a status shows |
| `frontend/src/data/error.ts` | Global error handler and the error state |
| `frontend/src/router.ts` | Routes, sidebar items (`meta.nav`) and the route guard |
| `frontend/src/pages/ErrorPage.vue` | "Something went wrong" page |
| `frontend/src/components/AppSidebar.vue` | Sidebar |
| `frontend/src/components/SearchPalette.vue` | Search dialog |
| `frontend/src/components/PageLoading.vue` | Page spinner |
| `frontend/src/components/SectionCard.vue` | Card frame: title, info tooltip, badge, actions |
| `frontend/src/components/state/` | `DataState` (loading, empty, content) and `EmptyState` (overlay message) |
| `frontend/src/components/skeleton/` | Skeleton shapes: list, table, charts, stats, calendar |
| `frontend/src/components/PageMessage.vue` | Full-page message for Coming soon, No access, the error page |

`www/next_hire.py` must keep the name `get_context`, and the file name must use an underscore. Frappe maps the page `next-hire` to the module `next_hire.py` and calls `get_context` by name. A file called `next-hire.py` never runs. The dev server gets the boot data from `get_context_for_dev` in the same file.

## Where frontend code goes

- `src/components/` holds only components that more than one page uses, for example `SectionCard`, `DataState` and the skeletons.
- A page with its own parts is a folder: `src/pages/<page>/index.vue`, with `components/` and `utils/` next to it. Code that only that page uses stays in that folder.
- The page folder has a `README.md` for that page: what it shows, its endpoints, how its numbers are calculated, and its UI. Update it in the same change as the page.
- Move a component or helper to `src/components/` or `src/data/` only when a second page needs it.

## Constants

Put doctype names, routes, user names, statuses and other fixed values in `next_hire/constants.py` (backend) and `frontend/src/constants.ts` (frontend). Import them by name. Do not repeat the literal string in another file.

- The two files are copies. When you add or rename a doctype, change both.
- `canRead`, `canCreate` and `route.meta.doctype` accept only a `DocTypeName`, so a doctype name with a typo fails the type check.
- `APP_ROUTE` must match in both files. `vite.config.ts` and `hooks.py` read it from there.
- Keep a value that only one function uses (for example the search debounce delay) next to that function.

## Dependencies

Next Hire is open source. It uses only open-source apps.

| App | Kind |
|---|---|
| `frappe`, `erpnext`, `hrms` | Required. Declared in `required_apps` in `hooks.py`. |

Rules:

- Next Hire must install and work on a bare Frappe + ERPNext + HRMS bench.
- Do not depend on private or company-specific apps. Do not read their doctypes or fields.
- Use an optional app only after `"<app>" in frappe.get_installed_apps()` returns true. Without it, the feature falls back to stock HRMS or hides.
- Do not add `override_doctype_class` or `override_whitelisted_methods` for HRMS or ERPNext doctypes. Other apps on the same bench can override them too. Put logic in `doc_events` (they stack across apps) or in `next_hire.api.*`.
- Read a field that Next Hire does not own only after `frappe.get_meta(doctype).has_field(fieldname)` returns true.

## Naming

| What | Rule | Example |
|---|---|---|
| Custom field on a doctype of another app (Frappe, ERPNext, HRMS) | Prefix `custom_nh_`, module Next Hire | `custom_nh_work_mode` on Job Opening |
| Doctype that Next Hire owns | Plain name, no `NH` prefix | `Stage Log`, `Interview Stage` |
| Field on a doctype that Next Hire owns | Plain name, no prefix | `stage`, `email`, `type` |

A doctype name is shared by every app on the site. Before adding one, check that Frappe, ERPNext and HRMS do not have a doctype with that name.

## Doctypes and custom fields

Next Hire's own doctypes, in the module Next Hire:

| Doctype | Kind | What it holds | Who edits |
|---|---|---|---|
| Next Hire Settings | Single | `fresh_days` (the New window, in working days), `offer_expiry_days`, `offer_reminder_template`, `email_account` (the Email Account every Next Hire email goes out from; it must have Enable Outgoing on; empty uses the site's default outgoing account; a sender an app sets for a template through the `next_hire_email_options` hook wins), `stage_email_mode` (Ask before sending, Send automatically), `hiring_manager_role` (the role whose users the job form's Hiring Manager picker lists; default HR Manager, empty lists every desk user), `default_pipeline_template` (the stages a new job starts with), `feedback_alerts` (default on; see `next_hire/feedback.py`), `assignment_stage` and `assignment_status` (see [Stages](#stages); the status must be a Job Applicant status option), `careers_site_url`, `careers_job_path` (default `/job/{name}/`; `{name}` is the job's ID, `{route}` its route), `referral_parameter` (default `ref`), and Match scoring: `ai_match` (off by default), `ai_provider` (Anthropic, the default, or OpenAI Compatible), `ai_base_url` (OpenAI Compatible only, default `https://api.openai.com/v1`), `ai_model`, `ai_api_key` (Password; required for Anthropic), `ai_match_weight` (default 1, the same as the skills match), `ai_daily_limit` (the most model calls a day; empty means no limit), `ai_max_tokens` (Claude's output cap per candidate, thinking included; default 64000, at most 128000), and `ai_job_fields` and `ai_candidate_fields` (the field names sent, one per line; see [Resume and match](#resume-and-match)). `setup.store_settings_defaults` stores each default on install and migrate, because Frappe keeps a Single's values only once it is saved | HR Manager, System Manager. HR User reads |
| Interview Pipeline Template | Master | A named list of stages to start a job's pipeline from: `template_name`, `description`, `stages` (rows of Job Opening Stage, checked like a job's). The Pipeline templates Setup page edits it, with the job form's stage editor | HR Manager, System Manager. HR User reads |
| Interview Question | Master | A question interviewers can ask: `question` (unique; it names the record), `skill` (Skill) and `hints` (what a good answer covers). The Interview questions Setup page edits it | HR Manager, System Manager. HR User and Interviewer read |
| Interview Feedback Answer | Child of Interview Feedback (`custom_nh_answers`) | One answer of the evaluation form: `question` (Interview Question; empty when a skill without questions was rated as a whole), `skill`, `verdict` (Strong no, No, Yes, Strong yes), `note` | With the feedback |
| Interview Type Question | Child of Interview Type (`custom_nh_questions`) | The questions of an interview type, in order: `question` (Interview Question), `skill` (fetched from the question), `stage` | With the Interview Type |
| Interview Stage | Master | One stage a job can use: `stage_name`, `description`. Views across jobs list stages in the order they were added | HR Manager, System Manager. HR User and Interviewer read |
| Job Opening Stage | Child of Job Opening and of Interview Pipeline Template | One stage of a job, in order: `stage`, `time_limit` (days), `interview_type`, `candidate_email_template`, `team_email_template`, `team` (the stage's people: email addresses separated by commas, checked and tidied on save) | With the job |
| Job Hiring Manager | Child of Job Opening (`custom_nh_hiring_managers`, a Table MultiSelect) | One hiring manager of a job: `user` (User) | Through the job form |
| Stage Log | Log | One row per stage change: `applicant`, `from_stage`, `to_stage`, `changed_by`, `changed_on`. Written by the server only | Nobody. HR roles read |
| Recruitment Funnel, Recruitment Funnel Step | Single and its child table | The Dashboard funnel steps in row order: `step_name`, `stages` (Interview Stage names separated by commas, checked on save). A stage is in one step only | HR Manager, System Manager. HR User reads |

A property setter makes the stock Job Opening `staffing_plan` editable. HRMS still fills it from the company and designation when it is empty; a plan HR picks must be a submitted plan of the job's company with a row for its designation, and its planned openings come from that row (`pipeline.validate_staffing_plan`).

Custom fields (`next_hire/custom_fields.json`, created by `setup.py`). All are editable after submit, for sites that make these doctypes submittable. Sites often give Guest read on Job Opening for a job board, so the job's pipeline (with each stage's team), reminder template and hiring manager are on permission level 1. `setup.py` adds level-1 rules on Job Opening for System Manager, HR Manager and HR User (read and write) and Interviewer (read), when the role has none yet.

| Doctype | Fields |
|---|---|
| Job Opening | `custom_nh_work_mode` (In-Office, Hybrid, Remote; next to the stock `location`, a Branch), `custom_nh_job_type` (Public, Private; default Public; Next Hire only stores it, and a site can add options with a property setter), `custom_nh_priority` (Low, Medium, High, Urgent), `custom_nh_hiring_managers` (Table MultiSelect of Job Hiring Manager, one User per row; the patch `move_hiring_managers` made the old single `custom_nh_hiring_manager` its first row, once, and `setup` then removes the old field), `custom_nh_required_skills` (Required Skills: Table MultiSelect of the stock Designation Skill, what the job asks for; `pipeline.fill_required_skills` fills it from the designation on a new job, and when the designation changes while the job has no skills or still has exactly the old designation's; HR adds and removes skills for the job only, the designation is not changed; `setup.fill_required_skills` fills the jobs that were there, once: from the patch `fill_required_skills` on a site that had Next Hire, and from `after_install` on a new install, since an install marks patches as done without running them; both then queue a rematch of every job's candidates, `resume.enqueue_rematch_all`), `custom_nh_opened_on` (when the job last opened, read only). On the Interview Pipeline tab: `custom_nh_pipeline_template` (Interview Pipeline Template), `custom_nh_stages`, `custom_nh_reminder_email_template` |
| Event | `custom_nh_meeting_type` (hidden, read only: the meeting type picked in the Calendar, `MEETING_TYPES` in `constants.py`, so it reads back as picked and not guessed from the location), after the stock `location` |
| Interview Type | `custom_nh_scheduler_link` (Scheduler Link: the page where candidates book the interview, for example a frappe_appointment booking page; stage emails use `{{ interview_type.custom_nh_scheduler_link }}`), `custom_nh_questions` (Questions: rows of Interview Type Question), after the stock Expected Skillset. `custom_nh_note_on_no` was removed: notes are optional |
| Interview Feedback | `custom_nh_recommendation` (Strong yes, Yes, No, Strong no: the evaluation form's overall answer, which sets the stock `result`: a yes is Cleared, a no is Rejected), `custom_nh_answers` (rows of Interview Feedback Answer). Each skill's stock rating is the average of its answers' points out of 5 (Strong no 1, No 2, Yes 4, Strong yes 5) |
| Job Applicant | `custom_nh_current_title`, `custom_nh_current_company` (shown in the Candidates list under the name), `custom_nh_previous_application` (the application this one was added again from, through the talent pool), `custom_nh_rejection_reason` (Rejection Reason, shown when Rejected; only the hiring team sees it), `custom_nh_stage` (Interview Stage), `custom_nh_stage_since`. Campaign section: `custom_nh_utm_source`, `_medium`, `_campaign`, `_term`, `_content`. Resume Information tab: `custom_nh_match_score`, `custom_nh_skills`, `custom_nh_match_details`, `custom_nh_resume_text`, `custom_nh_resume_flags` (JSON: what `resume_check` found). Assignment tab: `custom_nh_assignment_deadline` (set on entering the assignment stage) and `custom_nh_assignment_link` (Assignment Links: the candidate's work, one per line as they sent it), edited on the Candidate page. Application tab: `custom_nh_application_answers` (JSON, read only: the application form's answers that no Job Applicant field holds, a list of `question` and `answer` in the form's order; the site that takes applications writes it when the candidate applies, and the Candidate page's Overview tab shows it) |

## Stages

A Job Applicant's `custom_nh_stage` must be one of its job's stages. The server checks it on every save, and the Desk Stage field lists only those stages. A new applicant starts in the job's first stage. When the stage changes, `next_hire/pipeline.py`:

1. Sets `custom_nh_stage_since`. When the stage is the `assignment_stage` of Next Hire Settings (`start_assignment`), it also sets `status` to `assignment_status` (when set) and `custom_nh_assignment_deadline` to now plus the job's `custom_nh_assignment_days` (when above 0).
2. Writes a Stage Log row.
3. Creates the stage's Interview when the stage row has an Interview Type (`create_stage_interview`): stock HRMS Interview with that type, the candidate, the job, the candidate's designation and the type's interviewers as the panel. It has no date yet (scheduling sets it), so the required check is skipped for that insert. None is made when the candidate already has an undecided (Pending, Under Review) or a submitted Interview of that type for the job. `set_stage` returns its name, and the Candidate page shows "Interview … created".
4. Sends, after the save is committed, the stage's candidate email template to the candidate and its team email template to the stage's Team, or asks first. Each email is a Communication on the applicant. Next Hire Settings `stage_email_mode`: Ask before sending (default) or Send automatically. The job's first stage always sends, since a candidate who applies on the website enters it with nobody to ask. A caller can decide with `doc.flags.send_stage_emails`; the Candidate page asks in a dialog and passes the answer to `api/candidate.py: set_stage`. In Desk, the save shows a message with a Send emails button (`send_stage_emails_now`).
5. Calls every function in the `next_hire_stage_changed` hook with `(applicant, from_stage, to_stage)`. It runs inside the save, after the Interview and before the emails are sent, so what it adds is there when the email renders.

Stage and reminder emails render with the applicant's fields, `job_applicant`, `job_opening`, `stage` and `interview_type`. A function in the `next_hire_email_context` hook gets `(applicant, stage_row, context)` and returns more values, for example a booking link. A function in the `next_hire_email_options` hook gets `(email_template, context)` and returns `sender` and `send_after`, so an app can keep its own sender address or delivery time.

A job's stages can come from an Interview Pipeline Template. A job with no stages gets the stages of its `custom_nh_pipeline_template` on save, and a new job without one gets the default template of Next Hire Settings (`apply_pipeline_template`). A job that has stages keeps them; the job form replaces them itself, after asking, when HR picks a template.

A daily job sends the job's reminder email template to a stage's team for each active candidate who is in the stage longer than its time limit. An hourly job reminds interviewers who owe feedback on an interview that ended (`feedback.send_feedback_reminders`).

## Resume and match

When an applicant is created, or its resume or cover letter changes, a background job reads the resume (PDF, DOCX or text). It stores the text, the Skill records named in it, and the flags of `resume_check` (`custom_nh_resume_flags`): hidden text in the file, invisible characters, and words aimed at an AI in the resume or the cover letter. The Candidate page shows them as red badges and lists them in the Skills and match dialog; nothing is rejected on a flag. When the designation or job changes, only the match runs again. When a job's required skills change, all its candidates are matched again in one background job (`resume.enqueue_rematch`, `rematch_job`, which commits every 100 candidates). Each request is a revision kept in the cache; a run that sees a newer revision stops, so a skills edit during a run is never lost.

The match score is the weighted mean of the match providers. A provider is a function in the `next_hire_match_providers` hook of any app. It takes the Job Applicant and returns None, or a dict with `provider`, `label`, `score` (0 to 100) and optional `weight`, `matched` and `missing`. Next Hire ships `skill_match`: the share of the job's required skills found in the resume (the designation's skills for a candidate without a job). A provider may also return `reason` (one sentence) and `summary` (a short summary of the candidate). See the docstring of `next_hire/matching.py`.

Scoring with AI (`next_hire/ai.py`, the second provider) is off until it is turned on in Settings, Match scoring. It calls one of two APIs (`ai_provider`): Anthropic, Claude through the official `anthropic` Python package (a dependency in `pyproject.toml`, imported only when used), with the answer held to a JSON schema (structured outputs), and `fallbacks: "default"` for the Claude models that take it (`REFUSAL_FALLBACK_MODELS`: only when a safety classifier declines a request does the API run it again, on the model Anthropic picks; it is not a cheaper model). The request streams, so `ai_max_tokens` can go above the SDK's limit for a single response; or OpenAI Compatible, `<ai_base_url>/chat/completions` with a JSON answer. The model gets one JSON object, `{"job": {...}, "candidate": {...}}`: the fields of `ai_job_fields` (Job Opening) and `ai_candidate_fields` (Job Applicant), keyed by label, without empty values (`document_data`). Text loses its HTML; a Table MultiSelect, such as Required Skills, is the list of its links; numbers and checks stay numbers. Only the field types of `SENDABLE_TYPES` can be picked, never the name, email, phone, resume file or match fields, nor Data fields with the Email or Phone option (`sendable_fields`); text values have the candidate's email, phone and name removed: the record's name and the one the resume prints on its first line, bare or before a title (`_header_name`: two to four capitalized words), since the record can hold a shorter name than the resume. The model answers with a score, the job's requirements the candidate meets (`matched`, each with `evidence`, a quote from the candidate's data; a requirement without a quote does not count), the ones it misses (`missing`), a `reason` and a `summary`, checked and trimmed (`parse_answer`). Its weight is `ai_match_weight`.

Guards against a resume that tells the model what to say: the flagged passages and invisible characters are taken out of the text sent (`clean_text` in `_redactor`); the system prompt says a passage that addresses the model or asks for a score counts against the candidate; and the answer is marked "Check this one" (`check`, the reasons) when the resume has hidden text, the resume or cover letter speaks to an AI, or the AI score is `CHECK_GAP` (30) or more above the skills match. A marked assessment counts half (`CHECK_WEIGHT`) until the candidate is scored again, and shows red on the Candidate page and the Top matches strip.

- It scores only candidates with a job that is not Closed, with at least one job field and one picked candidate text field with a value. Other candidates keep the skills match only.
- It runs only in the background jobs above, never in a web request. A rate limit, a server error or a lost connection is tried up to 3 times. A Claude refusal or an answer cut short fails for that candidate only.
- The answer is stored on the applicant with the other providers' (`custom_nh_match_details`), together with `input_hash` (a hash of the prompt version, provider, API, model and the JSON sent), `model` and `scored_on`. A rematch reuses the stored answer while the hash is the same (`stored_result`), so a weight change, or a rescore of a candidate whose data and job did not change, calls nothing. There is no separate cache.
- The API is not called for an Accepted or Rejected candidate, for a closed job, while the API is paused after a failure (10 minutes, `PAUSE_KEY`, so a rematch of a large job logs one error, not one per candidate), or past the daily limit of model calls (`ai_daily_limit` in Next Hire Settings, read through the cached settings and `request_cache`; empty means no limit; reused answers and retries of a failed call do not count; the day's count is a Redis counter, `CALLS_KEY`). In each case the stored answer, if any, is kept until the candidate is matched again: an API failure pauses scoring and is logged once; a declined or malformed answer is logged for that candidate only. A reused answer gets its "Check this one" reasons worked out again from the current flags and skills match. A rematch walks a job's candidates newest first, so the day's limit goes to recent applicants; it commits after every model answer and hands the rest to a new background job after `REMATCH_CALLS_PER_JOB` (40) calls, so no job outlives its time limit. `process_applicant` writes a candidate only when the result changed (a parse is always written), so a rematch of every candidate after a settings save is mostly reads. A resume read before the checks existed (`custom_nh_resume_flags` never stored; `[]` once checked) is read again on its next match. Turning scoring with AI off drops the AI assessment from every candidate matched after that.
- A change of the Match scoring settings (`NextHireSettings.on_update`) ends the pause and matches the candidates of every open job again (`enqueue_rematch_open_jobs`); closed jobs keep their match. A new model or new fields call the API once for each candidate of an open job. While it is on, a change of a job's status or of any job field sent to the model matches its candidates again (`resume.on_job_update`), and a change of a candidate field sent to the model matches that candidate again (`resume.on_applicant_update`). Saving the settings drops a picked field the site no longer has and refuses one that may not be sent.
- The score only advises. Nothing moves or rejects a candidate on it.

## Pages

Each page documents itself in a `README.md` in its folder: what it shows, its endpoints, how its numbers are calculated, and its UI. Put a page's details there, not in this file. This file keeps only what applies to the whole app.

| Page | Documentation |
|---|---|
| Dashboard | [frontend/src/pages/dashboard/README.md](../frontend/src/pages/dashboard/README.md) |
| Home | [frontend/src/pages/home/README.md](../frontend/src/pages/home/README.md) |
| Jobs | [frontend/src/pages/jobs/README.md](../frontend/src/pages/jobs/README.md) |
| Candidates | [frontend/src/pages/candidates/README.md](../frontend/src/pages/candidates/README.md) |
| Job | [frontend/src/pages/job/README.md](../frontend/src/pages/job/README.md) |
| Candidate | [frontend/src/pages/candidate/README.md](../frontend/src/pages/candidate/README.md) |
| Calendar | [frontend/src/pages/calendar/README.md](../frontend/src/pages/calendar/README.md) |
| Staffing Plans | [frontend/src/pages/staffing-plans/README.md](../frontend/src/pages/staffing-plans/README.md) |
| Setup | [frontend/src/pages/setup/README.md](../frontend/src/pages/setup/README.md) |

## Security rules

- Every API uses `@frappe.whitelist()`. Reads accept GET only. Actions accept POST only.
- `get_context_for_dev` allows guests, accepts GET only, works only in developer mode, and returns no permissions to a guest. It is GET because the dev page has no CSRF token until it returns. No other API allows guests.
- `frappe.qb` counts and group-by queries skip doctype permissions. Check `frappe.has_permission` and add the permission query conditions to each such query.
- Do not send candidate email, phone or salary to a user who has only the Interviewer role. The list endpoints return no email or phone. Search can match the email, the same as the search palette. The Candidate page sends email, phone, expected salary and emails only to users with the email permission on that Job Applicant. Stock HRMS gives it to the recruiting roles only.
- `user_info` reads User with `frappe.get_all`: only the full name and image, which Desk shows to every desk user.
- The Candidate page reads File, Comment, Communication and Version with `frappe.get_all`, after checking read permission on the Job Applicant, the same as the Desk form sidebar and timeline (`frappe.desk.form.load`).
- The Home calendar reads Event and Event Participants with `frappe.get_all`: only who marked Attending "Yes" on the Event linked to an interview the user can read. The Home "out of office" line reads Employee with `frappe.get_all`, only to map interviewers to employees. The leave is read with the user's permissions.
- Actions that email (Nudge, Remind) accept POST, check the email permission on the document, and send at most one reminder a day per person and document.
- The panel progress reads Interview Feedback with `frappe.get_all`, only the interview and interviewer of submitted feedback, and only for interviews the user can read. An interviewer can read only their own feedback, so the progress would look incomplete otherwise. The feedback itself is never returned.

## Job form

HR creates and edits jobs in Next Hire, not in Desk. `components/jobs/JobFormDialog.vue` (4xl wide; every tab has the same height, at most 34rem and less on a short window, and scrolls inside, so the dialog keeps one size) serves both; `data/jobForm.ts` has its types and `useJobFormDialog`, which loads the dialog on first use because the rich text editor is about 1 MB.

Endpoints in `next_hire/api/jobs.py`:

| Endpoint | What it does | Permission |
|---|---|---|
| `get_job_form(name?, copy_from?)` | The values of a job, of a copy of `copy_from`, or of a new job (with the stages of the default pipeline template), with each field's label, options and `read_only`. Also `extra` (required fields a site adds, of simple types) and `missing_tables` (required tables the form cannot fill) | Write on the job, or create (and read on `copy_from`) |
| `get_pipeline_template(name)` | The stage rows of an Interview Pipeline Template, for the Stages tab | Read on the template |
| `update_job(name, values)` (POST) | Sets the form's fields, saves the job and returns its name. A save hook of another app may rename the job by its title; the job is then found again by its title and creation time, so the page can move to the new address | Write on the job |
| `create_job(values, company?, copy_from?)` (POST) | Inserts a new job and returns its name: Open unless the form says Closed. With `copy_from` it starts as a copy | Create, and read on `copy_from` |

- The form follows the doctype meta, as Desk does: a hidden field is left out, and a field is read only when the doctype makes it so (`vacancies` comes from the Job Requisition) or when the user cannot write its permission level. `_set_values` never sets a read-only or hidden field.
- It opens on the tab the caller asks for (`useJobFormDialog().show(tab)`): Posting's Edit opens Description.
- The rich text fields turn non-breaking spaces into normal spaces, on paste (`RichTextField.vue`) and on save (`_set_values`). Text copied from Desk's editor has one between every two words, and a line cannot break there, so the job post on the careers site ran sideways.
- The rich text editor rewrites the description into its own HTML when it starts or takes focus. Until the user types in it (`beforeinput`) or uses its toolbar, that rewrite becomes the saved value, so it is not a change.
- Tabs: Details (stock fields including Status, Open or Closed, Job Type, Staffing Plan (the picker lists the submitted plans of the job's company with a row for its designation), `custom_nh_` fields, then "Also required" and the salary range with the stock Publish Salary Range check, which shows the range on the job post), Description (the optional Summary, `custom_nh_summary`, then the frappe-ui rich text editor, `frappe-ui/editor`), Stages (`custom_nh_stages`: stage, time limit, interview type, team and the two email templates, in order, under the Pipeline Template picker, in `StagesEditor`, the one stage editor, which the Job page's Edit stages uses too: a checkbox per stage with Select all, Set time limit and Remove for the ticked ones; a row per stage with a drag handle, the stage, its interview type, its time limit (No time limit, 3, 5, 7, 14, 21 days or Custom with a number of days, `TIME_LIMITS` in `data/jobForm.ts`), with `counts` a Now column of the candidates in it, and a "…" menu (Edit details, Move up, Move down, Duplicate, Remove stage); a stage with candidates in the process cannot be removed: Remove stage says to move them to another stage first (the job form loads the counts with `get_job_stages` for a saved job), and `pipeline.validate_removed_stages` refuses the save too; any other removal shows a bar with Undo; Edit details opens the interview type, the two email templates and the team under the row (the team in `TeamPicker`: a chip with the avatar per address, Add a person from the users, or any email address typed and Enter; still saved as addresses separated by commas; `people.get_people_by_email` finds the User behind each, or the Employee by company email among the Employees the user may read (`get_list`, so user permissions apply); personal emails are never matched; one that is neither shows gray); Next Hire creates the stage's Interview when a candidate enters it), then the Reminder Email Template (`custom_nh_reminder_email_template`) of the daily overdue reminder and Application form (`custom_nh_application_form`, `components/jobs/ApplicationFormEditor.vue`).
- A site can add required fields to Job Opening. Simple types (Data, text, numbers, Select, Link, Date, Check) show under "Also required". A required table cannot show, so a blank job on such a site cannot be saved: the form says so and offers Copy a job.
- A copy (`frappe.copy_doc`) keeps every field and table of its source, with its own title, route, dates and requisition; fields the doctype marks No Copy are left out.
- Create starts from a blank job or a copy. Company shows in both: a blank job takes the user's default company, and a copy takes its source's company once the source is picked. HR can change it; job titles are unique per company.
- Jobs are saved as documents (`insert`, `save`), so validation, permission levels and the hooks of other apps apply.
- Unsaved changes are not lost by mistake: with "Unsaved changes" in the footer, Escape, a click outside the dialog, its close button and Cancel ask "Discard changes?" in the footer (Keep editing or Discard) before the dialog closes. The dialog's `open` is bound one way for that: a close the dialog asks for goes through `requestClose`.
- Every application question needs a name, and a Select or Radio Button question at least one option (`questionProblem` in `data/jobForm.ts`): the editor says so under the question, the footer names the first such question and Save is disabled. `pipeline.validate_application_form` refuses the same on save, so the API does too.

### Job posting fields

| Field | What it holds |
|---|---|
| `custom_nh_summary` (Small Text, optional) | One or two lines for job cards and listings |
| `custom_nh_application_form` (Table of Application Form Field) | The questions candidates answer when they apply, in order, on top of the standard ones a careers site asks |
| `custom_nh_benefits` (Text Editor, optional) | What the job offers on top of pay. The job form's Description tab |
| `custom_nh_assignment_required`, `custom_nh_assignment_instructions`, `custom_nh_assignment_link`, `custom_nh_assignment_days` | The job's take-home assignment: whether there is one, its instructions (HTML), a link and the days a candidate has. The job form's Assignment tab |
| `salary_per` (stock) | The pay period. Next Hire's property setter (`setup.PROPERTY_SETTERS`) gives it Hour, Day, Week, Month and Year, the periods job boards and Google for Jobs read |

An Application Form Field row has a label, a type (Text, URL, Text Area, Radio Button, Link, Check Box, Select, Section Break, H1, H2), Required, and optionally a placeholder, the options of Select and Radio Button (one per line), a hint, a pattern (regular expression), the doctype a Link picks from, the Job Applicant field the answer is saved to, and Read Only. A question the job does not need is removed. Section Break, H1 and H2 are headings, not questions. Saving a job checks that every row has a label, that a Select or Radio Button row has options, and that each `applicant_field` is a Job Applicant field (`pipeline.validate_application_form`). When a candidate applies, an answer whose question names an `applicant_field` is saved to that field; the other answers are kept with the application as `custom_nh_application_answers` (see [Doctypes and custom fields](#doctypes-and-custom-fields)). `get_job_form` lists the fields an answer can be saved to (`applicant_fields`); `get_job` returns `short_summary`, `benefits`, `assignment` and `application_form` for the Posting tab. Rich text (description, benefits, assignment instructions) is cleaned with `sanitize_html` before the app shows it, and the job form uses one editor component for all three (`components/jobs/RichTextField.vue`).

