# Next Hire — Claude Code guide

Opensource recruitment / ATS built on top of **Frappe HRMS** and **ERPNext**. Backend is a Frappe app (`next_hire`); frontend is a Vue 3 + frappe-ui SPA mounted at `/next-hire`.

This file is the entry point for Claude Code (and any agent that reads `CLAUDE.md` / `AGENTS.md`). Read it before touching code.

---

## 1. Repo layout

```
next_hire/
├── next_hire/              # Frappe app (Python)
│   ├── hooks.py            # app registration, overrides, scheduler, routes
│   ├── config/             # desk workspace / module config
│   ├── patches/            # DB migration patches
│   ├── public/             # static assets served by Frappe
│   ├── templates/          # Jinja (website)
│   └── www/                # website pages
├── frontend/               # Vue 3 SPA (frappe-ui, Vite, TS)
│   ├── src/
│   │   ├── main.ts
│   │   ├── router.ts       # web history base '/next-hire'
│   │   ├── pages/          # route components
│   │   └── App.vue
│   └── vite.config.ts
├── .claude/skills/         # symlinks to .agents/skills (Frappe skills)
├── .agents/skills/         # Frappe/skills + anything else we install
├── skills-lock.json        # pinned skill versions
├── pyproject.toml          # Python/ruff config (Python 3.14, Frappe 16)
└── hooks.py                # (inside next_hire/) — Frappe entry
```

Required apps (declared in `next_hire/hooks.py`): `frappe/erpnext`, `frappe/hrms`.

## 2. Dev commands

Backend (Python, from a `frappe-bench`):
```
bench --site <site> install-app next_hire
bench --site <site> migrate
bench --site <site> console
bench run-tests --app next_hire
```

Frontend (from the repo root):
```
yarn dev              # Vite dev server
yarn build            # production build
yarn lint             # ESLint
cd frontend && yarn type-check
```

Lint / format Python:
```
ruff check next_hire
ruff format next_hire
```

Pre-commit is wired up (`.pre-commit-config.yaml`): ruff, eslint, prettier, pyupgrade. Install once with `pre-commit install`.

## 3. Skills available in this repo

Installed via `npx skills add frappe/skills` (see `skills-lock.json`). All symlinked under `.claude/skills/`:

| Skill | When to use |
|---|---|
| `frappe-app-dev` | **Default for all backend work** — DocTypes, controllers, APIs, hooks, permissions, background jobs, caching, testing, Vue/frappe-ui frontend. |
| `code-style` | Any code edit — baseline conventions (prefer `frappe-app-dev` for Frappe-specific). |
| `frappe-code-review` | Before opening a PR; also runs on `/code-review`. |
| `ui-design` | Vue component layout, visual polish, spacing/typography. |
| `technical-writing` | Commit messages, PR descriptions, release notes, docs edits. |
| `fix-issue` | Takes a GitHub issue number / URL / markdown path and drives a reproduce → root-cause → fix loop. |
| `deep-app-audit` | User-invoked (`/deep-app-audit`). Multi-agent security + correctness pass. Run once per milestone. |
| `draft-security-advisory` | User-invoked. Turn a vulnerability report into a GitHub Security Advisory. |
| `resolve-backport-conflicts` | Only if the project adopts Mergify backports. |

Add a skill: `npx skills add frappe/skills --skill <name>` from the repo root.

## 4. Working conventions

- **Reuse before build.** Check stock ERPNext/HRMS and existing Frappe apps first, then write new. Consulting-driven, not development-driven.
- **Install cleanly on bare HRMS.** The app must work on any `erpnext` + `hrms` bench. No hard dependency on other apps.
- **Dynamic stages everywhere.** Interview pipeline stages vary per Job Opening — never hardcode a stage list in UI or API.
- **One source of truth for scores.** If an overall rating is derivable from question-level ratings, compute it — don't let users enter both.
- **Website Users have real identities.** Candidate activity must show the candidate, not "Guest" / "Administrator".
- Python 3.14, Frappe 16, tabs for Python indentation (ruff format), double quotes.
- Frontend: Vue 3 `<script setup>` + TS, frappe-ui components first, Tailwind for custom layout.
- Commit messages: Conventional-ish (`feat:`, `fix:`, `chore:`). pre-commit will stop you otherwise.

## 5. API conventions

- One file per functional area in `next_hire/api/`. Not one file per doctype.
- Decorate with `@frappe.whitelist()`. Use `allow_guest=False` by default — guest access must be a conscious choice.
- Permissions: let Frappe's doctype permissions enforce access. Don't short-circuit with raw SQL unless you've validated access via `frappe.has_permission(...)`.
- Return plain dicts/lists. Keep response shape stable; version via a new endpoint, not a breaking change.
- Translate user-facing strings with `_("…")`.
