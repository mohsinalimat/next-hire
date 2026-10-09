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
| A page change that takes more than 150 ms | `PageLoading` in the content area. `routeLoading` in `router.ts` controls it. |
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

## Search

- Open it with the Search item in the sidebar, or with Ctrl+K or Cmd+K.
- `SearchPalette.vue` uses the frappe-ui `CommandPalette` from `frappe-ui/experimental`, with `filterable` off because the server does the search.
- It calls the standard `frappe.client.get_list` for Job Applicant (name or email) and Job Opening (title), so the doctype permissions apply. It skips a doctype the user cannot read.
- It searches after 2 letters, 250 ms after the user stops typing.
- A result opens the Desk form for now. Change the link to the candidate or job page when those pages exist.

## Page status

| Route | Page | Status |
|---|---|---|
| `/` | Home.vue | All design sections laid out, each in its empty state. APIs next. |
| `/dashboard` | Dashboard.vue | All design sections laid out, each in its empty state. Page date range picker. APIs next. |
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
