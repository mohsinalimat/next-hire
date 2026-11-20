<div align="center">
<img src="frontend/public/images/logo.svg" height="128" width="128" alt="Next Hire Logo">
<h2>Next Hire</h2>
<br>
<b>Next Hire</b> is an open-source recruitment app (ATS) built on Frappe HRMS and ERPNext. HR runs the whole hiring flow from one app at <code>/next-hire</code>, without Desk.
</div>
<br>

## Key Features

1. **One hiring app**: Home, Jobs, Candidates, Calendar, Dashboard, Analytics, Settings and Setup in one Vue app. Each user sees only the pages that their roles allow.
2. **Stages per job**: each job has its own stages, team, required skills, application questions and reminder template. A stage can send emails and set the candidate's status.
3. **Candidate page**: stage, status log, resume, application answers, documents, interviews, feedback, emails and the job offer on one page. Candidates also show as a list or as a board by stage.
4. **Interview scheduling**: the Calendar shows the panel's free time. Schedule, reschedule and cancel interviews with Google Calendar invites and replies.
5. **Feedback and evaluation**: evaluation forms score each question asked. The panel gets feedback reminders, and the job owner gets an alert when feedback is late.
6. **Emails**: stage emails, and an email composer on the Candidate page that works like Desk's. All emails go out from one outgoing account.
7. **Match scoring**: a skills match against the job, and an optional AI assessment with Claude or an OpenAI-compatible API.
8. **Job offer**: create the Job Offer from the Candidate page.
9. **Dashboard and Analytics**: hiring numbers per job, stage and period.

## Prerequisites

Install these apps on your site before Next Hire:

- [ERPNext](https://github.com/frappe/erpnext): company, designations and the masters that hiring uses
- [Frappe HR](https://github.com/frappe/hrms): Job Opening, Job Applicant, Interview, Job Offer and the other recruitment doctypes

Optional:

- [Frappe Appointment](https://github.com/rtCamp/frappe-appointment): booking links that let candidates pick an interview slot

## Installation

Run these commands to install the app:

```bash
bench get-app https://github.com/rtCamp/next-hire.git --branch main
bench --site [site-name] install-app next_hire
bench --site [site-name] migrate
bench build --app next_hire
bench restart
```

Then open `/next-hire` on your site.


## Documentation

Read [docs/](docs/README.md) for the architecture, access control, frontend and performance rules. Each page has a `README.md` in its folder under `frontend/src/pages/`.

## Local development setup

See [docs/development.md](docs/development.md).

## Contributing

This app uses `pre-commit` for code formatting and linting. [Install pre-commit](https://pre-commit.com/#installation) and turn it on for this repository:

```bash
cd apps/next_hire
pre-commit install
```

Pre-commit runs these tools:

- ruff
- eslint
- prettier
- pyupgrade

AI coding agents read [AGENTS.md](AGENTS.md).

## License

AGPL-3.0
