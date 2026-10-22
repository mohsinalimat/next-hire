# Candidate page

What this page shows, the endpoints it calls and how its numbers are calculated. Rules that apply to every page are in [docs/architecture.md](../../../../docs/architecture.md) and [docs/frontend.md](../../../../docs/frontend.md).

Route: `/candidates/:name`, where `name` is the Job Applicant name. Candidate rows and board cards on Candidates and Job, the Home applicants card and candidate results in search open it.

## API

`next_hire/api/candidate.py`. Every endpoint first checks read permission on that Job Applicant, and refuses a name that does not exist.

| Endpoint | Returns |
|---|---|
| `get_candidate(name)` | The applicant fields, rating as stars out of 5, the job (when the user can read it), the owner (first user in `_assign`), the stage `journey`, `status_since`, `can_write`, `can_email`, the stage (`stage`, `stage_since`), the job's stages in order with their time limits (`stages`), the resume `skills`, and `match` (`score`, and each provider's result) |
| `get_interviews(name)` | `interviews`: the interviews that are not cancelled, newest first, at most 50, each with its panel (who submitted) and the feedback the user may read with its skill ratings. `offers`: the Job Offers. Each is `null` when the user cannot read the doctype |
| `get_documents(name)` | Files attached to the applicant, newest first, at most 100, with the resume marked, and the resume link |
| `get_activity(name, limit)` | Up to `limit` items (at most 100), newest first: applied, status changes, notes, emails, interviews, feedback and offers, with the people who did them |

- Email, phone, the expected salary and the emails in the activity go only to users with the email permission on the applicant (`can_email`).
- Status history: from the Version rows Frappe keeps when Track Changes is on for Job Applicant, one entry per change of `status`. Without them, the history is the current status since the application. `status_since` is the date of the last entry.
- Match: `score` is `custom_nh_match_score`, or null when no provider could score the candidate (a Percent column stores empty as 0, so the provider results decide).
- Ratings: stock Rating fields hold a fraction of 1. The page shows them as stars out of 5, to one decimal.
- Interview times come from the database as durations and are sent as "HH:MM". An interview can have no date; the page shows "No date".
- Feedback reads Interview Feedback through `frappe.get_list`, so an interviewer sees only their own. The panel's submitted flags come from `submitted_feedback`, so the pending reviewers are right for everyone.
- Notes and emails are sent as plain text, without HTML, and cut at 600 characters.

## Frontend

- Header: breadcrumbs (Jobs / job / candidate, or Candidates / candidate when the job is not readable), shown once the candidate loads, with a pulsing bar before, so the trail never changes under the user; a "…" menu with Open in Desk, Send email (for `can_email`) and Schedule interview (the Desk form for a new Interview with the applicant filled in), in this order as in Frappe CRM.
- Left column (350px, scrolls on its own from `lg` up): avatar, name, the status badge (the job is in the breadcrumbs, so the panel does not repeat it), and the stage with its days in stage against the time limit (red when over). For `can_write`: Move to stage (the job's stages in order, the current one checked and disabled) and Reject. A job without stages shows Move to stage disabled with "Add stages to the job" (users with write on Job Opening): the Job page with `?edit=stages`, which opens the job form on its Stages tab. The first tile is Time in stage, or Time in status when there is no stage. Statuses other than Rejected are changed in Desk or on the board. Move to stage calls `set_stage`; the server refuses a stage that is not the job's. A stage with an Interview Type creates its Interview (no date yet): a toast names it and the Interview tab reloads. When Next Hire Settings say Ask before sending and the stage has email templates (and is not the job's first stage), a dialog asks first: Move and send emails, or Move without emails. Reject is hidden once the candidate is Accepted or Rejected. Then two tiles (time in stage or status, next interview), Personal info, Profile info (designation, expected salary, applied, source, owner, rating), and Notes. The resume opens from the Overview tab and the Documents tab, not the panel. Emails are in the Activity tab, not the panel. A note is a Frappe comment (`frappe.desk.form.utils.add_comment`), so it also shows in Desk.
- Candidate journey (`journey` from `get_candidate`), pinned to the top of the right column while the tabs scroll under it: the job's stages in order, each once, with the date the candidate last entered it (from the Stage Log): done, current, then upcoming in gray with no date. A job without stages shows a hint instead. Only the stepper scrolls sideways; the column hides sideways overflow.
- Tabs (`?tab=`): Overview, Documents, Interview (with the count), Evaluation, Activity.
  - Overview: the next interview (date tile, time, panel), About (the cover letter as plain text), Offers, Skills and match (the match badge, each provider's matched skills in green and missing ones in gray, and the skills found in the resume), and the resume. A PDF resume shows in an `iframe`. Other files and links open in a new tab.
  - Documents: a `DataTable` of the files and the resume link: name, type (Resume, File or Link), added date and size. A row opens the file in a new tab.
  - Interview: the schedule (oldest first, undated last), a card per interview, and the open interview's feedback (`?interview=`, the first by default) with the pending panel members.
  - Evaluation: the average of all feedback ratings, the result (how many cleared and rejected), the panel members who submitted, a grid with each person's rating per skill, and each feedback. A skill whose ratings are 2 or more apart reads "Disagree". An average under 3.5 shows in orange.
  - Activity: the items grouped by day. Status changes show both status badges. Feedback, emails and notes show their text. The tab reloads after a note, an email or a status change.
- Send email uses `frappe.core.doctype.communication.email.make`, which checks the email permission, queues the email and links it to the applicant.
- Not built: the previous and next candidate buttons, the Add evaluation and question modals, and Send reminder.
