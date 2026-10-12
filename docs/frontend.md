# Frontend

## Design source

The NextHire design canvas is the source for every screen. It uses the Espresso design system, the same as frappe-ui. The app must look the same as the canvas. The canvas is read-only. Do not edit it.

Build only from the final boards:

| Screen | Board to use |
|---|---|
| Home | Home |
| Dashboard | Dashboard. Do not use "Dashboard · Fixed". |
| Candidates | Candidates · List, Board, Roles dropdown |
| Candidate profile | The Candidate · Fixed boards |
| Evaluate | Evaluate · Alt A |
| Questions | Questions modal · Alt C, steps 1 to 3 |

Jobs, Calendar, Tasks, Messages, Analytics, Job pipeline and the Scheduler have no designs.

## App shell

- `App.vue` wraps the app in `FrappeUIProvider` and `DesktopShell`. It shows `ErrorPage.vue` instead when `appError` is set.
- `AppSidebar.vue` reuses the Frappe CRM and Helpdesk sidebar layout:
  - frappe-ui `Sidebar` at its default width (`15rem`), with `border-e border-outline-gray-1`.
  - A `p-2` frame inside it, the same as Frappe CRM and Helpdesk. `AppMenu.vue` at the top copies CRM's `UserDropdown`: a 48px button with the 32px logo (`public/images/logo.svg`), "NextHire" in `text-base-medium` and the user name under it. It opens the menu: Open Desk, Dark/Light mode, Log out. Do not use frappe-ui `SidebarHeader`: its 28px logo and 40px trigger do not line up with the other apps.
  - A `ScrollArea` with Search (with the Mod+K hint) and Notifications, then the pages, then each section under a `SidebarLabel`. The pages are the routes with `meta.nav` that the user can read (`navRoutes()` in `router.ts`).
  - `SidebarCollapseToggle` at the bottom.
  - Do not use `<nav>` inside the sidebar. `Sidebar` already renders the navigation landmark.
- Images live in `frontend/public/images/`: `logo.svg` (the brand mark from the design, a white briefcase on `#0f3b33`), `favicon-32x32.png` and `favicon.ico`. The sidebar, the browser tab and the Frappe apps screen (`add_to_apps_screen` in `hooks.py`) use them. Do not copy an image into a component.
- In code, prefix a public path with `import.meta.env.BASE_URL`: it is `/` on the dev server and `/assets/next_hire/frontend/` in the build. In `index.html`, use the absolute path (`/images/...`); Vite adds the base at build time.
- Each page puts its title in `PageHeader` as frappe-ui `Breadcrumbs` (`text-lg-medium`), the same as Frappe CRM and Helpdesk. Do not use `PageHeaderTitle`: it is `font-semibold` and looks heavier than the other apps. The shell moves the header to the top bar.
- The sidebar has a right border, `border-e border-outline-gray-1`. frappe-ui `Sidebar` draws no border itself.

## Layouts

A route with `meta: { layout: "blank" }` renders without the sidebar. The 404 page uses it. Every other page shows the sidebar.

## Loading states

| When | What shows |
|---|---|
| First load, until the first route is ready | `PageLoading` alone, full window, no shell |
| A page change that takes more than 150 ms | `PageLoading` in the content area, centered. `routeLoading` in `router.ts` controls it. `App.vue` sets `DesktopShell :scroll="!routeLoading"`: the shell's scroll area gives its content no height, so a spinner inside it sits at the top. |
| A section inside a page loads data | The section shows its skeleton, pulsing. Do not block the whole page. |
| A section has no data | The section shows its skeleton, faded, with a title and description on top |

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

## Charts

The Dashboard charts copy the design board, so they are drawn with HTML and SVG in the card components, not with a chart library:

| Card | How it is drawn |
|---|---|
| Total application, Time to fill | `TrendChart.vue`: SVG lines (optional area fill), a tick column, grid lines, a hover guide and a tooltip |
| Recruitment funnel, Applicants by source, Sources of hire, Average time to hire | Bars made of `span` elements, with widths in percent |
| Hires by department | A `conic-gradient` ring with the total in the middle and a legend |
| Hiring plan vs actual | Bar pairs on a tick column, with the month and the actual/planned ratio under each pair |

Rules:

- Colors come from the frappe-ui tokens the board uses: `--chart-categorical-*`, `--chart-sequential-*`, `--surface-orange-6`, `--surface-pink-7` and `--surface-teal-7`. They change with dark mode. `SERIES_COLORS` in `pages/dashboard/utils/chart.ts` holds the shared order. "Not set" and "Others" are gray.
- `niceTicks` gives the axis ticks. A step is never less than 1, because the dashboard counts people and days.
- In scoped CSS, write a half-step spacing key with brackets: `theme("spacing[2.5]")`. `theme("spacing.2.5")` reads `.5` as a nested key and gives an invalid value.
- The spacing scale has half steps only up to 19.5 and stops at 128. For a larger fixed size from the board, use scoped CSS with a comment.
- Keep `DataState` and the skeletons around each chart, so loading and empty cards look the same as on Home.
- `pages/dashboard/index.vue` imports `frappe-ui/charts` only for the `--chart-*` color tokens. No chart component is used. Without the import, the funnel and the violet bars have no color. `vite.config.ts` excludes `frappe-ui/charts` from `optimizeDeps`, the same as `frappe-ui/experimental`.
- The KPI tiles are plain HTML, the same as the board. They do not use `NumberCard`.
- The card title is semibold and the info icon shows a pointer, on Home and Dashboard (`SectionCard`). Both boards use a 600 weight title.
- The change line (`ChangeNote`) always shows. "—" means there is no number for the previous period. The caption is the board's copy: "vs last 30 days" (it follows the date range).

## Dashboard cards

- Each card is a component in `pages/dashboard/components/` and calls its API with `useDashboardCall`. The call starts when the card mounts. Put `v-if` on the card, not inside it, so a card the user cannot read makes no request.
- `useDashboardCall` creates `useCall` with `immediate: false`. Its own watcher on the endpoint and params calls `submit` when they change, so a card reloads when the date range, its filter or its search changes. Do not set `refetch: true` on that `useCall`: it would send a second request for every change.
- `useDashboardCall` (`pages/dashboard/utils/api.ts`) is stale while revalidate. Every change of the date range, a filter or a search sends a request. When the same params were loaded before, the card shows that answer at once and the fresh answer replaces it quietly, with no dimming. The cache is in memory only (at most 50 answers), because it holds HR numbers. Do not use `useCall`'s `cacheKey`: that writes to IndexedDB and does not key by params.
- Bind `DataState :loading` to `pending` (no data yet: the skeleton pulses) and `:refreshing` to `refreshing` (new params load while the old data shows: the content dims under a spinner and the card keeps its height). An empty or failed card pulses its skeleton while it refreshes.
- Do not bind `loading && !data` from `useCall`. `loading` is false for the tick before the first request, which flashes the empty state, and `useFetch` keeps the old `data` while a new request runs.
- `DataState` takes `error`. A failed call shows "Could not load this report" and the server message.
- Select items cannot have an empty value. `JobTableToolbar` uses `__all__` for "All departments" and sends no department to the API.

## Search

- Open it with the Search item in the sidebar, or with Ctrl+K or Cmd+K.
- `SearchPalette.vue` uses the frappe-ui `CommandPalette` from `frappe-ui/experimental`, with `filterable` off because the server does the search.
- It calls the standard `frappe.client.get_list` for Job Applicant (name or email) and Job Opening (title), so the doctype permissions apply. It skips a doctype the user cannot read.
- It searches after 2 letters, 250 ms after the user stops typing.
- A first search shows a spinner and "Searching…" in the list. A new search while results are listed shows a small spinner at the end of the input.
- A candidate row shows an avatar with initials, the name over a smaller gray line (email · designation), and the status badge. A job row shows a briefcase in a circle the same size as the avatar.
- `CommandPaletteItem` puts no gap between the prefix and the label, so the prefix carries `mr-2.5`.
- Status badges use `StatusBadge` (`components/StatusBadge.vue`). The status values are in `constants.ts` (`JobApplicantStatus`, `JobOpeningStatus`, `JobOfferStatus`) and the colors in `data/status.ts`. A status that a site adds shows gray.
- A result opens the Desk form for now. Change the link to the candidate or job page when those pages exist.

## Page status

| Route | Page | Status |
|---|---|---|
| `/` | Home.vue | All design sections laid out, each in its empty state. APIs next. |
| `/dashboard` | pages/dashboard/index.vue | Done. Every card reads its API. Page date range, a department picker on Time to fill, search and department filters on the two job tables. |
| `/jobs`, `/candidates`, `/calendar`, `/tasks`, `/messages`, `/job-pipeline` | ComingSoon.vue | Placeholder |
| `/no-access` | NoAccess.vue | Done |

## Border radius

frappe-ui uses a numbered radius scale: `rounded-1` (4px) to `rounded-9`, plus `rounded-none` and `rounded-full`. The old names `rounded`, `rounded-sm`, `rounded-md`, `rounded-lg` and `rounded-xl` do not exist. Tailwind drops them without an error, and the element renders with square corners.

When you copy markup from Frappe CRM or Helpdesk, map the old names: `rounded` → `rounded-4`, `sm` → `1`, `md` → `5`, `lg` → `6`, `xl` → `7`, `2xl` → `8`.

## Icons

frappe-ui draws icons from `lucide-<name>` CSS classes. The Tailwind plugin makes a class only when it finds the name in a scanned file. Keep icon names as full string literals in `src/` (for example in `meta.nav` in `router.ts`), so the scan finds them. If you send an icon name from Python, add that file to `content` in `tailwind.config.js`.

## Type checking

`src/env.d.ts` must not declare `module '*.vue'`. `vue-tsc` types `.vue` files without it. The shim also breaks `frappe-ui/experimental`: its legacy ListView files expect to have no types, and the shim gives them types.

## Rules

- Use frappe-ui components first. Use Tailwind only for layout.
- Use design tokens such as `text-ink-gray-8` and `bg-surface-base`. Do not hardcode colors or spacing. The logo is the only exception.
- Load data with `useCall`, `useList` or `useDoc` from frappe-ui.
