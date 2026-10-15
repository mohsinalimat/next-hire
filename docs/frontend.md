# Frontend

## Design source

The NextHire design canvas is the source for every screen. It uses the Espresso design system, the same as frappe-ui. The app must look the same as the canvas. The canvas is read-only. Do not edit it.

Build only from the final boards:

| Screen | Board to use |
|---|---|
| Home | Home |
| Dashboard | Dashboard. Do not use "Dashboard · Fixed". |
| Jobs | Jobs · List |
| Candidates | Candidates · List, Board, Roles dropdown |
| Candidate profile | The Candidate · Fixed boards |
| Evaluate | Evaluate · Alt A |
| Questions | Questions modal · Alt C, steps 1 to 3 |

Calendar, Tasks, Messages, Analytics, Job pipeline and the Scheduler have no designs.

## App shell

- `App.vue` wraps the app in `FrappeUIProvider` and `DesktopShell`. It shows `ErrorPage.vue` instead when `appError` is set.
- `AppSidebar.vue` reuses the Frappe CRM and Helpdesk sidebar layout:
  - frappe-ui `Sidebar` at its default width (`15rem`), with `border-e border-outline-gray-1`.
  - A `p-2` frame inside it. `AppMenu.vue` at the top copies CRM's `UserDropdown`: a 48px button with the 32px logo (`public/images/logo.svg`), "NextHire" in `text-base-medium` and the user name under it. It opens the menu: Open Desk, Dark/Light mode, Log out. Do not use frappe-ui `SidebarHeader`: its 28px logo and 40px trigger do not line up with the other apps.
  - A `ScrollArea` with Search (with the Mod+K hint) and Notifications, then the pages, then each section under a `SidebarLabel`. The pages are the routes with `meta.nav` that the user can read (`navRoutes()` in `router.ts`).
  - `SidebarCollapseToggle` at the bottom.
  - Do not use `<nav>` inside the sidebar. `Sidebar` already renders the navigation landmark.
- Images live in `frontend/public/images/`: `logo.svg` (the brand mark from the design, a white briefcase on `#0f3b33`), `favicon-32x32.png` and `favicon.ico`. The sidebar, the browser tab and the Frappe apps screen (`add_to_apps_screen` in `hooks.py`) use them. Do not copy an image into a component.
- In code, prefix a public path with `import.meta.env.BASE_URL`: it is `/` on the dev server and `/assets/next_hire/frontend/` in the build. In `index.html`, use the absolute path (`/images/...`); Vite adds the base at build time.
- Each page puts its title in `PageHeader` as frappe-ui `Breadcrumbs` (`text-lg-medium`). Do not use `PageHeaderTitle`: it is `font-semibold` and looks heavier than the other apps. The shell moves the header to the top bar.
- The sidebar has a right border, `border-e border-outline-gray-1`. frappe-ui `Sidebar` draws no border itself.

## Layouts

A route with `meta: { layout: "blank" }` renders without the sidebar. The 404 page uses it. Every other page shows the sidebar.

A route with `meta: { fill: true }` fills the content area and scrolls its own parts. Jobs and Candidates use it (see Tables).

## Loading states

| When | What shows |
|---|---|
| First load, until the first route is ready | `PageLoading` alone, full window, no shell |
| A page change that takes more than 150 ms | `PageLoading` in the content area, centered. `routeLoading` in `router.ts` controls it. `App.vue` sets `DesktopShell :scroll="!routeLoading"`: the shell's scroll area gives its content no height, so a spinner inside it sits at the top. |
| A section inside a page loads data | The section shows its skeleton, pulsing. Do not block the whole page. |
| A section has no data | The section shows its skeleton, faded, with a title and description on top |

## Page state in the URL

Rule: every tab, filter, search, sort, date range and view a page offers lives in the URL query, so a page with its filters can be shared, bookmarked and reloaded, and Back undoes a change.

- Use `useQueryState(key, default)` for a string and `useQueryJson(key, default)` for structured values (`src/data/query.ts`). They write with `router.replace`, so a filter change adds no history step. A value equal to its default is left out of the URL.
- A URL can be edited by hand, so never trust its values. A key with fixed values passes them: `useQueryState(key, default, allowed)`, and any other value reads as the default. `useQueryJson(key, default, isValid)` checks the parsed shape, and without `isValid` the value must be the same kind as the default (an array for an array). A bad value never breaks the page.
- Writes in the same tick are merged into one URL change. A write while an earlier `router.replace` is still running builds on that query, not on `router.currentRoute`, which changes only when the navigation ends. Otherwise the second write puts back a value the first one removed.
- A search box keeps what is typed in a local ref and writes the URL after the debounce.
- The Candidates filter menu keeps rows being edited in the menu. Only complete rows go in the URL.
- A card on a page with several cards prefixes its keys with the card (`openings_q`, `pipeline_department`).
- Not in the URL: how many rows are loaded ("Load More"), open menus and dialogs.

| Page | Keys |
|---|---|
| Home | `schedule` (today, week, past, day), `day` (the picked calendar day), `evaluations` (all, waiting, ready) |
| Dashboard | `range` (30, 90, 365), `time_to_fill_department`, `pipeline_q`, `pipeline_department`, `openings_q`, `openings_department` |
| Jobs | `state` (the status menu), `q`, `department`, `sort` |
| Candidates | `job`, `stage` (a Filter row), `view` (list, board), `q`, `filters` (JSON rows `[field, operator, value]`), `sort` |

## Wait states and errors

Rule: every wait shows feedback, and every failed request shows a toast.

| Wait | Feedback |
|---|---|
| A card or table has no data yet | Its skeleton pulses (`DataState`, `DataTable`) |
| New params load while old data shows (filters, search, sort, tab, date range) | The content dims under a spinner. The Filter button spins, and the search box shows a spinner |
| More rows load ("Load More", "Show more") | That button spins (`loading`). The rows already shown stay as they are |
| An action runs (Shortlist, Reject, add a task, move a card) | The clicked button spins, or a spinner sits on the row or card. The other actions on that row are disabled |
| A small part loads (calendar month, filter sources, stage counts) | A small `Spinner` next to it, the `loading` prop of the control, or the old values dim |

- `useCachedCall` exposes `pending`, `refreshing` and `fetching`. Bind them, do not add a second loading flag.
- A quiet refresh of params already on screen shows nothing. The data is there and updates when the answer comes.
- Every failed request goes through `showError` (`src/data/notify.ts`): an error toast with the server's own message. `errorMessage` reads `messages` (the `_server_messages` of a `call()` error), or the text after the exception type of a `useCall` error, and strips the HTML. Never show `error.message` of a request error directly: it is the URL and the exception type. `useCachedCall` calls it for every endpoint. A card that has no data also shows the error inline. The same message within 4 seconds shows once.
- Do not catch an error and do nothing.

## Cards, skeletons and empty states

This follows the Helpdesk home page. A card never shows a blank area.

Wrap each card body in `DataState`:

```vue
<SectionCard title="Applicants to review">
  <DataState :loading="res.loading" :empty="!res.data?.length" title="No new applicants" description="New applications will show here.">
    <template #skeleton><SkeletonList lead="avatar" /></template>
    <!-- real rows -->
  </DataState>
</SectionCard>
```

Pick the skeleton that has the same shape as the real content:

| Content | Skeleton |
|---|---|
| Rows with an avatar or icon | `SkeletonList` (`lead`: `avatar`, `icon` or `none`) |
| Table | `SkeletonTable` (`columns`: relative widths) |
| Vertical bar chart | `SkeletonBarChart` (`series: 2` for plan vs actual) |
| Funnel or share by source | `SkeletonBars` (`shape`: `funnel` or `share`) |
| Donut with legend | `SkeletonDonut` |
| Line chart | `SkeletonLineChart` |
| Numbers with labels | `SkeletonStats` (`tiles` for bordered KPI tiles) |
| Month calendar | `SkeletonCalendar` |

Write the empty title as a plain fact ("No new applicants") and the description as what will show there.

`EmptyState` is the overlay inside a card. `PageMessage` is the full-page message used by Coming soon, No access and the error page. Do not mix them.

## Data loading

Watch sources that send a request must be strings or other plain values, never a new array or object: those count as a change every time the watcher re-runs, so every URL change would send the request again and abort the one in flight.

Every page calls its custom endpoints with `useCachedCall` (`src/data/call.ts`), through a page wrapper: `useDashboardCall`, `useHomeCall`, `useJobsCall`, `useCandidatesCall`. The rules below apply to all of them. `reload()` fetches the same params again quietly, for example after Shortlist or after closing a task.

## Search

- Open it with the Search item in the sidebar, or with Ctrl+K or Cmd+K.
- When the palette closes, its dialog gives focus back to the Search item, and the browser draws a keyboard focus ring there because the user typed. `AppSidebar.vue` drops that focus when the palette was opened with the mouse or the shortcut. Opened with Enter or Space, focus stays on the item.
- `SearchPalette.vue` uses the frappe-ui `CommandPalette` from `frappe-ui/experimental`, with `filterable` off because the server does the search.
- It calls the standard `frappe.client.get_list` for Job Applicant (name or email) and Job Opening (title), so the doctype permissions apply. It skips a doctype the user cannot read.
- It searches after 2 letters, 250 ms after the user stops typing.
- A first search shows a spinner and "Searching…" in the list. A new search while results are listed shows a small spinner at the end of the input.
- A candidate row shows an avatar with initials, the name over a smaller gray line (email · designation), and the status badge. A job row shows a briefcase in a circle the same size as the avatar.
- `CommandPaletteItem` puts no gap between the prefix and the label, so the prefix carries `mr-2.5`.
- Status badges use `StatusBadge` (`components/StatusBadge.vue`). The status values are in `constants.ts` (`JobApplicantStatus`, `JobOpeningStatus`, `JobOfferStatus`) and the colors in `data/status.ts`. A status that a site adds shows gray.
- A result opens the Desk form for now. Change the link to the candidate or job page when those pages exist.

## Tables

Every data table (Jobs, Candidates, the Home jobs card, the Dashboard Job Pipeline and Job Opening cards) uses `components/DataTable.vue`, built on `List` from `frappe-ui/list`:

- Columns are `{ key, label, width, align, minWidth? }`. `minWidth` (px) is the narrowest a column can be dragged, for content that must fit, such as the five rating stars (88px). A width saved narrower than that is raised to it. `width` is a grid track: a fixed size ("8rem") or `minmax(…, Nfr)` for a column that takes the free space. `min-table-width` keeps narrow windows scrolling sideways.
- The table's minimum width is the sum of the columns' minimum widths, gaps and padding (`tableMinWidth`). It must never be narrower than its columns: the rows would overflow past the sticky header's background and show through it.
- A resized column gets exactly the width set. The spare width goes to the flexible (`fr`) columns not resized. When every flexible column was resized, the last of them stretches (`minmax(<width>, 1fr)`), so the rows always reach the table's right edge.
- Columns can be resized: drag the right edge of a header cell. The grip shows faint when the header cell is hovered, darker over the grip, and thicker while dragging. It uses `bg-surface-gray-*`: the frappe-ui preset has `outline-*` only for borders and `ink-*` only for text, so `bg-outline-*` and `bg-ink-*` classes do not exist. The column then has a fixed px width. Double-click the edge to reset it. With `storage-key`, widths are kept in this browser (`localStorage`, `next-hire:column-widths:v2:<key>`). `frappe-ui/list` has no resizing of its own, so `DataTable` adds the handle.
- The header is sticky. Cells come from the `#cell` slot (`{ column, row }`), inside a `ListCell`. Numbers use `align: "right"`.
- `row-route` makes the whole row a link: a route object for an app page (a `RouterLink`), or a URL string (a plain link, used for Desk). The link covers the row (`absolute inset-0`), the `frappe-ui/list` pattern for rows with buttons. A button in a cell needs `class="relative"` to sit above it.
- Loading, empty and failed states draw skeleton rows under the real header. On a page they fill the table area. In a card, `skeleton-rows` matches the rows the card shows. A refresh dims the rows under a spinner.
- On Jobs and Candidates the route has `meta.fill`, so `App.vue` turns the shell's scroll area off and the page fills the height. The title, tabs and toolbar stay at the top, the rows scroll under the header, and the footer (`components/TableFooter.vue`, frappe-ui `ListFooter`) stays at the bottom with the page size, "Load More" and "N of M". While anything loads, "Load More" and the page size are disabled.
- Lists load page by page with `usePagedCall` (`src/data/paged.ts`): the first page is a cached call, and each "Load More" or "Show more" asks for the next page with `offset` and appends it. No request asks for more than one page, because the endpoints cap a request at 100 rows.
- `ListFooter` uses `<Button>` without importing it, so `main.ts` registers frappe-ui `Button` globally.
- Totals show once: on the tabs (Jobs states, Candidates stages) and in the footer.

## Pages

Page-specific UI (Home, Dashboard cards and charts, Jobs, Candidates) is documented in each page's `README.md`, listed in [architecture.md](architecture.md#pages).

## Page status

| Route | Page | Status |
|---|---|---|
| `/` | pages/home/index.vue | Done. Every card reads its API. |
| `/dashboard` | pages/dashboard/index.vue | Done. Every card reads its API. Page date range, a department picker on Time to fill, search and department filters on the two job tables. |
| `/jobs` | pages/jobs/index.vue | Done |
| `/candidates` | pages/candidates/index.vue | Done. List and board |
| `/calendar`, `/tasks`, `/messages`, `/job-pipeline` | ComingSoon.vue | Placeholder |
| Any route the user cannot read | NoAccess.vue, shown by `App.vue` at the same URL | Done |

## Border radius

frappe-ui uses a numbered radius scale: `rounded-1` (4px) to `rounded-9`, plus `rounded-none` and `rounded-full`. The old names `rounded`, `rounded-sm`, `rounded-md`, `rounded-lg` and `rounded-xl` do not exist. Tailwind drops them without an error, and the element renders with square corners.

When you copy markup from Frappe CRM or Helpdesk, map the old names: `rounded` → `rounded-4`, `sm` → `1`, `md` → `5`, `lg` → `6`, `xl` → `7`, `2xl` → `8`.

## Icons

frappe-ui draws icons from `lucide-<name>` CSS classes. The Tailwind plugin makes a class only when it finds the name in a scanned file. Keep icon names as full string literals in `src/` (for example in `meta.nav` in `router.ts`), so the scan finds them. If you send an icon name from Python, add that file to `content` in `tailwind.config.js`.

## Linting

`no-undef` is off in `eslint.config.js`, as typescript-eslint advises. It does not know the DOM types and globals (`MouseEvent`, `HTMLElement`, `setTimeout`) in `.vue` files, and `vue-tsc` already reports undefined names.

## Type checking

`src/env.d.ts` must not declare `module '*.vue'`. `vue-tsc` types `.vue` files without it. The shim also breaks `frappe-ui/experimental`: its legacy ListView files expect to have no types, and the shim gives them types.

## Rules

- Use frappe-ui components first. Use Tailwind only for layout.
- Every link to Desk opens in a new tab: `target="_blank" rel="noopener"` on an `<a>`, `window.open(url, "_blank", "noopener")` in code. A frappe-ui `Button` with `href` already does it. Build the URL with `deskUrl` (`src/data/desk.ts`).
- Use the frappe-ui default variants: a `Button` without `variant` (subtle gray) beside the default `TextInput`, `Select` and `Combobox`. Only the page's main action is `variant="solid"`. Do not use `outline`, even where a design board draws it.
- Do not set `type="search"` on a `TextInput`. Chrome and Safari then draw their own clear button (a blue ×) that does not match frappe-ui.
- Use design tokens such as `text-ink-gray-8` and `bg-surface-base`. Do not hardcode colors or spacing. The logo is the only exception.
- Load data with `useCall`, `useList` or `useDoc` from frappe-ui.
