# Next Hire docs

Read these files before you change the app. They record what is built, why, and what is still open.

| File | What it covers |
|---|---|
| [architecture.md](architecture.md) | Layers, folders, constants, dependencies, security rules, and the list of page docs |
| [access-control.md](access-control.md) | Boot data, doctype permissions, the route guard, the error page, and how to add a protected page or API |
| [frontend.md](frontend.md) | App shell, design source, frappe-ui components, page status |
| [performance.md](performance.md) | Rules that keep pages fast: bounded lists, top-N menus with search, grouped queries, paging, caching |
| [development.md](development.md) | Local setup, commands, tests, known problems |

## Page docs

Each page documents itself in a `README.md` in its folder (`frontend/src/pages/<page>/`): what it shows, its endpoints, how its numbers are calculated, and its UI. See [architecture.md](architecture.md#pages).

## Sources outside the repo

These live in the team workspace, not in the repo:

- NextHire design canvas (Claude Design, Espresso design system). Read-only. The UI is built from it.
- Next Hire MVP Architecture page (Claude artifact). Component-by-component data map and the open questions.
- Google Docs: Existing recruitment system, Priority tracker, ATS features, Meeting notes.

Ask a team member for access.
