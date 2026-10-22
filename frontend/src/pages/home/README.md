# Home page

What this page shows, the endpoints it calls and how its numbers are calculated. Rules that apply to every page are in [docs/architecture.md](../../../../docs/architecture.md) and [docs/frontend.md](../../../../docs/frontend.md).

## API

`next_hire/api/home.py` has one GET endpoint per card. Each card renders only when the user can read its doctype, so a hidden card makes no call.

| Endpoint | Card | Read permission it checks |
|---|---|---|
| `get_summary` | Greeting line, KPI tiles | None for the call. Each number checks its own doctype and is `null` when the user cannot read it |
| `get_interviews` | Schedule (`when`: `today`, `week`, `past`, or `day` with `day`, a date picked on the calendar). Each interviewer has `accepted` | Interview |
| `get_interview_days` | Month calendar dots | Interview |
| `get_out_of_office` | "N interviewers out of office today" | Leave Application, Interview |
| `get_applicants_to_review` | Applicants to review | Job Applicant |
| `get_tasks` | My ToDos | ToDo |
| `get_offers` | Offers in flight | Job Offer |
| `get_pending_feedback` | Pending feedback | Interview. The average also needs Interview Feedback, and is left out without it |
| `get_evaluations` | Evaluations | Interview |
| `nudge_offer` (POST) | Offers in flight, Nudge | Email on the Job Offer |
| `remind_feedback` (POST) | Pending feedback, Remind | Email on the Interview |
| `get_time_off` | Your time-off balances | Leave Application |

How each number is calculated:

| Number | Calculation |
|---|---|
| Open roles | Job Openings with status Open. The caption sums their `vacancies` |
| New applicants | Applicants created in the last 7 days, against the 7 days before |
| Interviews this week | Interviews scheduled Monday to Sunday of this week, not cancelled, against last week |
| Offers out | Submitted offers with status Awaiting Response. The caption counts those dated in the last 7 days |
| Joined | Employees linked to a Job Applicant (`job_applicant`) whose `date_of_joining` is in the last 30 days, against the 30 days before |
| Greeting line | Interviews today, the user's open hiring ToDos (see My ToDos) with a due date before today, applicants created since yesterday |
| Applicants to review | The newest applicants with status Open. The ring and badge show the match score (`custom_nh_match_score`), or the applicant rating when there is no score. "New" and the header count use the New window: applicants created within `fresh_days` working days (Next Hire Settings) |
| Accepted check on an avatar | The stock Event linked to the interview (`reference_doctype` Interview) has the interviewer as a participant with Attending "Yes" |
| Out of office | Panel members of today's interviews whose Employee (`user_id`) has approved leave today |
| Offer expiry | `offer_date` plus `offer_expiry_days` (Next Hire Settings), in days from today. Without the setting the badge shows how long the offer waits. Red when expired or due today, amber within 3 days |
| My ToDos | Open hiring ToDos allocated to the user: linked to a recruitment doctype (`HIRING_DOCTYPES` in `constants.py`) or to no document. ToDos from other apps (CRM, Helpdesk, Projects) are left out. Dated ones by due date, then undated ones, newest first. The checkbox closes the ToDo. Add creates a ToDo allocated to the user with no link, so it shows here |
| Offers in flight | Submitted offers waiting for a reply, oldest first. The bar shows the replies of offers dated in the last 90 days |
| Held interview | Scheduled in the last 30 days, status Pending or Under Review, and its end time has passed |
| Pending feedback | For each held interview, each panel member (Interview Detail) without submitted Interview Feedback. The average is days from the interview date to the feedback, for feedback of the last 90 days |
| Nudge | Shows when Next Hire Settings has a Job Offer Reminder Template. Sends it, rendered with the Job Offer, to the candidate as a Communication on the offer. At most one a day per offer |
| Remind | Shows when HR Settings has a feedback reminder template (the stock HRMS one). Sends it, rendered with the Interview, to the panel member. At most one a day per person and interview |
| Evaluations | Held interviews, newest first, with submitted feedback against the panel size. All feedback in means ready to decide |
| Time-off balances | HRMS `get_leave_details` for the user's active Employee record |

## Frontend

The board's sections, top to bottom: greeting line, KPI tiles, schedule with the month calendar, Jobs, then Applicants to review, My ToDos and Offers in flight, then Pending feedback, then Evaluations and Your time-off balances.

- Each card is a component in `pages/home/components/`. `index.vue` puts `v-if` with `canRead` on each one.
- The schedule bar color follows the interview type. Today's next interview has a gray background.
- The schedule card is 24rem high from `lg` up. The interview list fills it down to the "out of office" line and scrolls inside it.
- The month calendar's days are frappe-ui `Button`s. Today is red. Clicking a day lists that day's interviews (`when=day`) and the title shows the day. Clicking today goes back to the Today tab. frappe-ui has no public mini calendar that can mark days, so the grid is drawn here.
- Overlapping avatars (interview panel, out of office) use `components/AvatarStack.vue`. The hovered avatar comes to the front (`hover:z-10`) and lifts and grows a little in 150 ms. The stack uses `isolate`, so that z-index stays inside it. With reduced motion the avatar only comes to the front.
- `SectionCard` sets `text-base` on its body, so card content without its own size is 14px.
- An applicant opens the Candidate page, and a job row opens the Job page. Interviews, offers and ToDos open their Desk form. Each interview has a Feedback button that opens the candidate's Evaluation tab (`/candidates/<name>?tab=evaluation`).
- A row with a button (interviews, offers, pending feedback) is a `div` with the Desk link under its content (`absolute inset-0`). The buttons are `relative`, so they sit above the link.
- Applicants to review has no actions; the reviewer opens the candidate.
- The Jobs card's Add new opens the job form (see [docs/architecture.md](../../../../docs/architecture.md#job-form)).
- The Jobs card's first column reads Job Title, the Job Opening field label. Its Status is Open or Closed.
- Not on Home yet: the "behind target" note, the Stuck candidates card and the offer CTC.
