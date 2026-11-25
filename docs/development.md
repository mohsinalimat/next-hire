# Development

## Local bench

These steps use Frappe Manager, which runs the bench in Docker containers. The example site is `erp.localhost`. Any bench with Frappe, ERPNext and HRMS works. The app folder is mounted into the container, so an edit on the host is the same file in the bench.

Start and stop the site:

```
fm start erp.localhost
fm stop erp.localhost
```

Run a bench command in the container:

```
docker exec -u frappe <frappe-container-id> bash -lc 'cd /workspace/frappe-bench && bench --site erp.localhost <command>'
```

The web server does not reload Python files. Restart the site after a Python change.

## Frontend dev server

1. Copy `frontend/.env.example` to `frontend/.env`.
2. Set `VITE_SITE_NAME` and `VITE_SITE_PORT` to your site. For Frappe Manager, use `erp.localhost` and `80`.
3. From the repo root, run `yarn dev`.
4. Open `http://erp.localhost:5173/next-hire`.

The dev server sends `/api`, `/login`, `/app`, `/desk`, `/assets`, `/files` and `/private` to Frappe. Without `.env` it sends nothing, and every API call fails.

## Checks before a commit

```
uvx ruff check next_hire
uvx ruff format next_hire
cd frontend && yarn lint && yarn type-check
cd frontend && npx vite build
```

## Tests

```
bench --site <test-site> run-tests --app next_hire
```

Run one test file:

```
bench --site <test-site> run-tests --module next_hire.tests.test_dashboard
```

Each test file has this command in a comment on its first lines. Start a new test file with the same comment.

Run tests on a separate test site. The tests create users and records, so do not run them on a site with real data.

## Known problems

| Problem | Cause | Fix |
|---|---|---|
| The page loops through `/login?redirect-to=...` | Dev server had no API proxy, and the old route guard sent every failed call to login | Fixed in the route guard. Also make sure `frontend/.env` exists. A call that fails because the session ended shows one "Log in" toast (see [frontend.md](frontend.md#wait-states-and-errors)). |
| A guest still sees the app after a change to `www/next_hire.py` | The web server still runs the old Python | Restart the site |
| The page hook does not run: no guest redirect, no CSRF token | The file was named `www/next-hire.py`. Frappe looks for `next_hire.py`. | Fixed. Keep the underscore. |
| Dev server: `Could not run 'bench list-app-sites'` with a `FileNotFoundError` traceback on start | frappe-ui's site banner runs `bench list-app-sites` on the host to print the site URLs. When bench runs in a container, the host `bench` cannot start the bench's Python | `vite.config.ts` leaves out the banner plugin (`frappeui-site-banner-plugin`). The URL is `http://<site>:5173/next-hire`. |
| Dev server: `Could not resolve "#utils/dayjs"` or `"#utils/debounce"` during dependency optimization | Vite pre-bundles `frappe-ui/experimental`, `frappe-ui/charts` and `frappe-ui/editor` with esbuild, which cannot read frappe-ui's `#utils/*` import map. For the editor it shows as a 504 "Outdated Optimize Dep" and the Edit job dialog does not open | `vite.config.ts` excludes these subpaths from `optimizeDeps`. Do not remove them. Add any other frappe-ui subpath that fails the same way. |
| Dev server prints `Could not run 'bench list-app-sites'` | frappe-ui tries to list sites for its start banner. bench runs in Docker, not on the host. | Ignore it. It is a warning and the dev server works. |
| The app shows "Next Hire cannot reach the server" and the API returns `App next_hire is not installed` (HTTP 417) | The site database was restored or replaced, and the new copy does not have the app installed | `bench --site <site> install-app next_hire` |
| A sidebar icon does not show | Its `lucide-*` class was not generated | See Icons in [frontend.md](frontend.md) |
| `yarn build` fails with `indexHtmlPath is required in buildConfig options` | The frappe-ui Vite plugin finds the app name, and so the path of `www/next-hire.html`, only when the app is inside a bench, at `<bench>/apps/next_hire`. A plain checkout has no bench around it. | Build from the app folder of a bench. The CI workflow does this. |

## End-to-end tests

The Playwright suite is in `tests/e2e`. Its [README](../tests/e2e/README.md) explains the roles, the `.env` file and how to write a test.

Run it against a site you can throw away, because the tests create and delete records:

```
cd tests/e2e
yarn install
npx playwright install chromium
cp .env.example .env    # then fill it in
yarn e2e:tests
```

Every pull request runs the whole suite on a new site. The workflow is `.github/workflows/e2e-tests.yml`:

1. A `lint` job runs ESLint, Prettier and the test id check on the suite.
2. The `E2E` job installs Frappe, ERPNext, HRMS and this app on the runner, builds the frontend inside the bench copy of the app, and creates the site `test_site`.
3. `tests/e2e/ci/seed.py` finishes the setup wizard and creates the logins, their Employee records, the mail account and the Settings values. It writes the variables of `.env` for the run.
4. The site runs with a web server, three workers, the scheduler and Mailpit. `tests/e2e/ci/mail_flush.py` sends the Email Queue every 2 seconds, so mail reaches Mailpit about 10 seconds after the app queues it.
5. The suite runs with `playwright.ci.config.js`. The run keeps the HTML report, with the screenshots and traces of the failures, as an artifact.

The versions of Frappe, ERPNext and HRMS are in the `env` block of the workflow. They are the versions of the QA site. Change them together with the QA site. The seed values and the logins are written in the docstring of `seed.py`. The workflow needs no secrets, because the password of the run is made at the start of the job.

Change `seed.py` when the suite needs another baseline record, and change the workflow when the setup of the app changes (a new required app, a new build step).
