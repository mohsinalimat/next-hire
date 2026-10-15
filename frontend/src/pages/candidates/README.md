# Candidates page

What this page shows, the endpoints it calls and how its numbers are calculated. Rules that apply to every page are in [docs/architecture.md](../../../../docs/architecture.md) and [docs/frontend.md](../../../../docs/frontend.md).

## API

`next_hire/api/candidates.py` has three endpoints, and each checks read permission on Job Applicant: `get_candidates` (one page of candidates), `get_stages` (the count per stage) and `get_job_options` (the job menu). `get_job_options` also needs read on Job Opening, and returns no jobs without it.

- The stage is the Job Applicant status. The tabs and board columns are the status options, so a status that a site adds shows too. Rejected comes last. The board shows every stage as a column.
- Without a job, the page shows candidates of open jobs (`job_title.status = Open`). With a job, that job's candidates.
- "All" means the active candidates: every status except Accepted and Rejected.
- Filters: `search` (name or email) and `conditions`, a JSON list of `[field, operator, value]` rows from the Filter menu. `CONDITIONS` in `candidates.py` lists the allowed fields and operators: `rating` (`=`, `>=`, `<=`, in stars), `source` (`=`, `!=`), `applied_on` (`between` with "from,to", `=`, `>`, `<`, on the date part of `creation`, whole days). Any other field or operator is refused. A row without a value is skipped.
- Sort: last activity (`modified`), applied (`creation`), name.
- Rating is the stock `applicant_rating`, shown as stars out of 5.
- Owner is the first user in the standard `_assign` column.
- Next step comes from the candidate's interviews and offers: an interview that took place and waits for a decision ("Feedback pending"), else the next interview, else a submitted offer waiting for a reply.
- The board calls `get_candidates` once per column with that status, 10 cards at a time. Dragging a card, or picking a stage in its Move menu, sets the status through `frappe.client.set_value`. Only users with write permission on Job Applicant can move cards.
- The job menu (`get_job_options`) lists at most 10 open jobs, newest posted first (the created date when `posted_on` is empty), with their active candidates, and the selected job. A search by title finds the others. It also returns the number of open jobs for the subtitle. See [performance.md](../../../../docs/performance.md).
- Rows and cards open the Desk form until the candidate page exists.

## Frontend

- List and Board views (`?view=board`). The job (`?job=`) and stage (`?stage=`) are in the URL.
- Header as on the board: "All Candidates" (or the job) with the scope and the active and rejected counts on the left; search, job, Filter, Sort and the List/Board switch on the right, on one row from `lg` up. There are no stage tabs: "Stage is …" is a Filter menu row (`?stage=`), and on the board it shows only that stage's column. The board shows one column per stage, every status the site's Job Applicant has, Rejected last.
- Job: a frappe-ui `Combobox` that loads its own options (`get_job_options`): the 10 newest open jobs with their active candidates, and a server search (`:filterable="false"`, `v-model:query`) for the others. It does not reload when the other filters change.
- The search box and the job picker also show as rows in the Filter menu (`useFilterRows`, `src/data/filters.ts`), so the Filter count, "Clear all filters" and the × cover them. Typing in either place updates the other. Jobs does the same with its search and department.
- Filter menu (`components/FilterMenu.vue`, shared by Jobs and Candidates): it opens empty, "Add filter" picks a field, and each row has a field `Combobox`, an operator `Select` and a value control (`Select`, `Combobox`, `DatePicker`, or `DateRangePicker` for Applied on "is between"). The same filters apply to the list and the board. A row applies when it has a value. The × next to the Filter button and "Clear all filters" remove every row.
- On the board, each column scrolls its own cards under its header.
- Board cards can be dragged to another column to change the status, when the user can write Job Applicant. Each card also has a Move menu (the arrows button in its footer, shown on hover or keyboard focus) for keyboard users. It lists every stage, also those a Stage filter hides from the board; the card then leaves the filtered view. The card link covers the whole card, so the menu sits beside it, not inside it. The move is optimistic: the card goes to the top of the new column and both counts change at once, with a small spinner on the card while the status saves. On success nothing more happens: no reload. On failure the card goes back to its old place, the counts go back, and the error toast shows the server's message. `usePagedCall` has `take` and `put` for this; the next answer from the server replaces the local change. Show more starts from the server rows loaded minus the cards moved out, and skips any card already shown, so a move never makes it skip or repeat a card.
- The Rating column shows the stock Applicant Rating as frappe-ui `Rating` stars, read only (`disabled`), to the nearest half star (`step: 0.5`). Only the stars earned show (`max` is the rating rounded up), and the cell clips them so they never cover the next column. frappe-ui draws each star as two halves clipped at 50%, which leaves a hairline down the middle; `style.css` lets the left half overlap the right by half a pixel. Remove that rule once frappe-ui fixes it. Unrated candidates show "—".
- Not built: Match (shows Rating), the candidate's company, row selection.
