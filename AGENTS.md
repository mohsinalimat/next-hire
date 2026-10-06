# AGENTS.md

Entry point for AI coding agents (Codex, Cursor, Zed, Aider, etc.) that honor the `AGENTS.md` convention.

**All project context, repo layout, dev commands, skills, and conventions live in [`CLAUDE.md`](./CLAUDE.md).** Read that first.

## Quick orientation

- **What this is**: `next_hire` — an opensource ATS built on Frappe HRMS + ERPNext. Backend = Frappe app in `next_hire/`. Frontend = Vue 3 + frappe-ui SPA in `frontend/`, mounted at `/next-hire`.
- **Required apps**: `frappe`, `erpnext`, `hrms`.
- **Dev loop**: `yarn dev` (frontend) + `bench start` (backend). `bench --site <site> migrate` after schema changes.
- **Tests**: `bench run-tests --app next_hire`, `cd frontend && yarn type-check`.
- **Lint / format**: `ruff check next_hire`, `yarn lint`. pre-commit runs both.

## Hard rules

- Install cleanly on bare `erpnext` + `hrms`. No hard dependency on any other app.
- Interview pipeline stages are **dynamic per Job Opening** — never hardcode.
- Candidate activity attribution must resolve the Website User's real identity, not "Guest".
- One source of truth for evaluation scores (compute, don't double-enter).

## Skills

Project-scoped Frappe skills live in `.claude/skills/` (symlinks into `.agents/skills/`). The one you want for 90% of backend work is **`frappe-app-dev`**. See `CLAUDE.md` for the full list.
