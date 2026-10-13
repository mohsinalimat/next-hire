# Home page

What this page shows, the endpoints it calls and how its numbers are calculated. Rules that apply to every page are in [docs/architecture.md](../../../../docs/architecture.md) and [docs/frontend.md](../../../../docs/frontend.md).

## API

`next_hire/api/home.py` has one GET endpoint per card. Each card renders only when the user can read its doctype, so a hidden card makes no call.

| Endpoint | Card | Read permission it checks |
|---|---|---|
| `get_summary` | Greeting line, KPI tiles | None for the call. Each number checks its own doctype and is `null` when the user cannot read it |
| `get_interviews` | Schedule (`when`: `today`, `week`, `past`, or `day` with `day`, a date picked on the calendar) | Interview |
| `get_interview_days` | Month calendar dots | Interview |
| `get_out_of_office` | "N employees out of office" | Leave Application |
| `get_applicants_to_review` | Applicants to review | Job Applicant |
| `get_tasks` | My ToDos | ToDo |
| `get_offers` | Offers in flight | Job Offer |
| `get_pending_feedback` | Pending feedback | Interview. The average also needs Interview Feedback, and is left out without it |
| `get_evaluations` | Evaluations | Interview |
| `get_time_off` | Your time-off balances | Leave Application |

How each number is calculated:

| Number | Calculation |
|---|---|
| Open roles | Job Openings with status Open. The caption sums their `vacancies` |
| New applicants | Applicants created in the last 7 days, against the 7 days before |
| Interviews this week | Interviews scheduled Monday to Sunday of this week, not cancelled, against last week |
| Offers out | Submitted offers with status Awaiting Response. The caption counts those dated in the last 7 days |
| Hires | Submitted accepted offers dated in the last 30 days, against the 30 days before |
| Greeting line | Interviews today, the user's open hiring ToDos (see My ToDos) with a due date before today, applicants created since yesterday |
| Applicants to review | The newest applicants with status Open. The badge counts those created in the last 7 days. Shortlist and Reject set the status to Shortlisted or Rejected through `frappe.client.set_value` |
| My ToDos | Open hiring ToDos allocated to the user: linked to a recruitment doctype (`HIRING_DOCTYPES` in `constants.py`) or to no document. ToDos from other apps (CRM, Helpdesk, Projects) are left out. Dated ones by due date, then undated ones, newest first. The checkbox closes the ToDo. Add creates a ToDo allocated to the user with no link, so it shows here |
| Offers in flight | Submitted offers waiting for a reply, oldest first. The bar shows the replies of offers dated in the last 90 days |
| Held interview | Scheduled in the last 30 days, status Pending or Under Review, and its end time has passed |
| Pending feedback | For each held interview, each panel member (Interview Detail) without submitted Interview Feedback. The average is days from the interview date to the feedback, for feedback of the last 90 days |
| Evaluations | Held interviews, newest first, with submitted feedback against the panel size. All feedback in means ready to decide |
| Time-off balances | HRMS `get_leave_details` for the user's active Employee record |

## Frontend

The board's sections, top to bottom: greeting line, KPI tiles, schedule with the month calendar, Jobs, then Applicants to review, My ToDos and Offers in flight, then Pending feedback, then Evaluations and Your time-off balances.

- Each card is a component in `pages/home/components/`. `index.vue` puts `v-if` with `canRead` on each one.
- The schedule bar color follows the interview type. Today's next interview has a gray background.
- The schedule card is 24rem high from `lg` up. The interview list fills it down to the "out of office" line and scrolls inside it.
- The month calendar's days are frappe-ui `Button`s. Today is red. Clicking a day lists that day's interviews (`when=day`) and the title shows the day. Clicking today goes back to the Today tab. frappe-ui has no public mini calendar that can mark days, so the grid is drawn here.
- Overlapping avatars (interview panel, out of office) use `pages/home/components/AvatarStack.vue`. The hovered avatar comes to the front (`hover:z-10`) and lifts and grows a little in 150 ms. The stack uses `isolate`, so that z-index stays inside it. With reduced motion the avatar only comes to the front.
- `SectionCard` sets `text-base` on its body, so card content without its own size is 14px.
- Rows open the Desk form of the interview, offer, applicant or ToDo.
- Not on Home yet, because stock HRMS has no data for them: the "behind target" note, the Stuck candidates card, the Remind and Nudge buttons, the offer CTC, and the match score (the ring and badge show the applicant rating instead).
