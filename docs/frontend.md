# Frontend

## Design source

The NextHire design canvas is the source for every screen. It uses the Espresso design system, the same as frappe-ui. The app must look the same as the canvas. The canvas is read-only. Do not edit it.

The boards set the layout and content. Where a board and a frappe-ui component differ, use the component as frappe-ui ships it: its corners, type, spacing and variants. Do not restyle a component to match a board.

Build only from the final boards:

| Screen | Board to use |
|---|---|
| Home | Home |
| Dashboard | Dashboard. Do not use "Dashboard · Fixed". |
| Jobs | Jobs · List |
| Candidates | Candidates · List, Board, Roles dropdown |
| Job | Job · Project Manager · Pipeline, Hiring plan and Posting |
| Candidate profile | The Candidate · Fixed boards |
| Evaluate and Questions | Questions modal · Alt C, steps 1 to 4 (approved) |
| Calendar | Calendar · Espresso · Week, Month, Agenda; Calendar · New event (side panel); Calendar · Reschedule modal |

## App shell

- `App.vue` wraps the app in `FrappeUIProvider` and `DesktopShell`. It shows `ErrorPage.vue` instead when `appError` is set.
- `App.vue` keys each page by its route name and params, not the query. Opening another candidate or job mounts a fresh page, so nothing of the last record stays on screen. A tab or filter change on the same record keeps the page.
- `AppSidebar.vue` reuses the Frappe CRM and Helpdesk sidebar layout:
  - frappe-ui `Sidebar` at its default width (`15rem`), with `border-e border-outline-gray-1`.
  - A `p-2` frame inside it. `AppMenu.vue` at the top copies CRM's `UserDropdown`: a 48px button with the 32px logo (`public/images/logo.svg`), the app name (`APP_NAME` in `constants.ts`) in `text-base-medium` and the user name under it. It opens the menu: Open Desk, Dark/Light mode, Log out. Do not use frappe-ui `SidebarHeader`: its 28px logo and 40px trigger do not line up with the other apps.
  - A `ScrollArea` with Search (with the Mod+K hint) and Notifications (the unread count as a blue badge; it opens `NotificationsSheet.vue`, the canvas board "Notifications · Side sheet": a modal panel beside the sidebar over the page (Escape closes it wherever the focus is, Tab stays inside it, and closing gives the focus back to Notifications), with N unread, Mark all as read, All, Unread and Mentions, the items by day with the candidate's job and current status ("Designer · Open", for users who may read the candidate), the mention's text and, on a mention and for those users, the candidate's stages (`NotificationJourney.vue`: "Step 3 of 7 · <stage>" and the steps in a row, the same journey as the Candidate page; each step keeps its width, so a job with more stages than fit scrolls sideways, starting at the current one), a read or unread toggle, and Show older; an item opens its Next Hire page, else its Desk form in a new tab. The app has no realtime socket: `data/notifications.ts` refreshes the count every minute while the tab is visible and on window focus), then the pages, then each section (Planning, Analytics, Setup, the order of HRMS's Recruitment sidebar) as a `SidebarGroup` in the same list, so the gaps stay even, drawn as the HRMS sidebar draws a group: a frappe-ui `SidebarItem` with the group's icon and a chevron at the end (down when open, right when folded), then its pages indented without icons. In the icon-only sidebar a divider replaces the group row and the pages show their icons. Setup starts folded. The choice is kept in the browser (`localStorage`, `next-hire:sidebar-collapsed`), and opening one of a section's pages unfolds it, which the user can fold again. The pages are the routes with `meta.nav` that the user can read (`navRoutes()` in `router.ts`). A page without its own item names one in `meta.navParent`, and that item shows as active: the Job page marks Jobs, the Candidate page marks Candidates.
  - `SidebarCollapseToggle` at the bottom.
  - Do not use `<nav>` inside the sidebar. `Sidebar` already renders the navigation landmark.
- Records the hiring flow creates have no list page. They open where HR works with them: an Interview on the Calendar's day view with its side panel (`interviewRoute` in `data/interviews.ts`; Home's schedule and the Candidate page's interviews), feedback and the decision on the candidate's Evaluation tab (Home's pending feedback and evaluations), a Job Offer or a ToDo in the record dialog (`openRecord`). Referrals come in through the job's referral link (the "Ask for referrals" board).
- Images live in `frontend/public/images/`: `logo.svg` (the brand mark from the design, a white briefcase on `#0f3b33`), `favicon-32x32.png` and `favicon.ico`. The sidebar, the browser tab and the Frappe apps screen (`add_to_apps_screen` in `hooks.py`) use them. Do not copy an image into a component.
- In code, prefix a public path with `import.meta.env.BASE_URL`: it is `/` on the dev server and `/assets/next_hire/frontend/` in the build. In `index.html`, use the absolute path (`/images/...`); Vite adds the base at build time.
- Each page puts its title in `PageHeader` as frappe-ui `Breadcrumbs` (`text-lg-medium`). Do not use `PageHeaderTitle`: it is `font-semibold` and looks heavier than the other apps. The shell moves the header to the top bar.
- The sidebar has a right border, `border-e border-outline-gray-1`. frappe-ui `Sidebar` draws no border itself.

## Layouts

A route with `meta: { layout: "blank" }` renders without the sidebar. The 404 page uses it. Every other page shows the sidebar.

A route with `meta: { fill: true }` fills the content area and scrolls its own parts. Jobs and Candidates use it (see Tables).

## Small screens

Every page works on a phone (375px) and a tablet (768px). At 768 the sidebar is open, so a page has about 530px. The shell's scroll area hides sideways overflow: content wider than its box is cut off and cannot be reached.

- `data/screen.ts` has `isPhone` (below 640px) and `isNarrow` (below 1024px). Use Tailwind classes (`max-sm:`, `sm:`, `flex-wrap`, `min-w-0`) first, and these refs only when the markup must change.
- Navigation: on a phone the sidebar is a drawer, not an icon rail, so every page shows its label and section. The menu button sits at the start of the page header (`App.vue`, with room made in `style.css`). The drawer closes on a page change, Escape or a tap beside it (`navOpen` in `data/screen.ts`).
- List toolbars use `components/PhoneToolbar.vue`. Wider than a phone it renders its slots in place: `#start` (Refresh), the default slot (search), then `#more`. On a phone it shows Refresh, the search and a More options button that opens `#more` in a dialog; a dot on the button shows that a filter is set. Candidates, Jobs, the Job page's Candidates tab, Staffing Plan, the Setup lists and the Analytics filters use it. The Calendar keeps its own Filters popover.
- On a phone the Jobs status legend and the list footer's page sizes are hidden, Top matches starts folded (`top=1` in the URL shows it), and the number tiles on Home, Dashboard and the Job page sit two to a row; an odd last tile takes the full row.
- Page header: the action group is `shrink-0`, so the breadcrumb truncates and stays visible. On a narrow screen the header keeps its main buttons and the ... menu, and the other buttons move to the top of the ... menu (Candidate, Job). On a phone a solid main button shows only its icon, with an `aria-label` (Create job, Add candidate, the Setup pages' New, New Staffing Plan, Schedule interview). Detail pages use `components/PageBreadcrumbs.vue`: on a phone it shows only the last two crumbs, the parent cut to 7rem, instead of frappe-ui's "..." menu (Job, Candidate).
- Rows of tabs or filters that cannot fit scroll sideways (`overflow-x-auto`) or wrap. Put the scroll on a wrapper around a `TabList`, not on the `TabList`: its underline sits 1px below the list and the scroll box would cut it off.
- Tables scroll sideways inside their card with a minimum width. Every column scrolls, the first one too.
- On a phone the Job page scrolls as a whole under the pinned header, and its Candidates list or board is one screen tall (`100dvh` less the header), so scrolling down gives it the full screen.
- Card grids use `minmax(min(<size>, 100%), 1fr)`, so a card is never wider than the page.
- Side panels (the Calendar's interview panels) cover the calendar below 1024px. Dialogs keep their buttons on screen: button rows wrap, and long forms scroll inside the dialog.
- The Settings dialog shows its sections as a Select on a phone instead of the side list.
- The app installs from the browser (Chrome's Install app or Add to Home Screen). `frontend/public/manifest.webmanifest` opens `/next-hire` in its own window, with the icons in `frontend/public/images` (`icon-*` for Android, the maskable ones with the briefcase inside the safe zone, `apple-touch-icon.png` for iOS). There is no service worker, so the installed app needs the network like the browser tab.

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
- A search box is `components/DebouncedInput.vue`: it keeps what is typed and writes the URL 300 ms after the last key.
- The Candidates filter menu keeps rows being edited in the menu. Only complete rows go in the URL.
- A card on a page with several cards prefixes its keys with the card (`pipeline_q`, `pipeline_department`).
- A list's page size (`?rows=100`, `usePageLength` in `src/data/paged.ts`) is in the URL. Not in the URL: how many rows are loaded ("Load More"), open menus and dialogs.

| Page | Keys |
|---|---|
| Home | `schedule` (today, week, past, day), `day` (the picked calendar day), `evaluations` (all, waiting, ready) |
| Dashboard | `range` (30, 90, 365), `pipeline_q`, `pipeline_department`, `pipeline_stages` (the picked stage columns) |
| Jobs | `state` (the status menu), `q`, `department`, `designation`, `filters` (JSON rows `[field, operator, value]`), `sort`, `columns` (the keys shown, in order), `layout` (the saved layout open) |
| Candidates | `job`, `overdue`, `view` (list, board), `q`, `filters`, `sort`, `columns`, `layout` |
| Job | `tab` (pipeline, plan, posting), and on Pipeline `view` (board, list), `q`, `stage`, `sort` |
| Candidate | `tab` (overview, documents, interview, evaluation, activity), `interview` (the interview open on the Interview tab), `rounds` (all, panel, attention: the Interview tab's round filter). `evaluate` opens the Evaluate modal for that interview and then leaves the URL (the scorecard link) |
| Staffing Plan, Setup pages | `q`, `state` (Staffing plans: draft, submitted, cancelled), `filters`, `sort` (Setup pages). `open` opens a record's dialog and then leaves the URL |

## Wait states and errors

Rule: every wait shows feedback, and every failed request shows a toast.

| Wait | Feedback |
|---|---|
| A card or table has no data yet | Its skeleton pulses (`DataState`, `DataTable`) |
| New params load while old data shows (filters, search, sort, tab, date range) | The content dims under a spinner. The Filter button spins, and the search box shows a spinner |
| More rows load ("Load More", "Show more") | That button spins (`loading`). The rows already shown stay as they are |
| An action runs (Reject, Nudge, Remind, bulk Open or Close, add a task, move a card) | The clicked button spins, or a spinner sits on the row or card. The other actions on that row are disabled |
| A small part loads (calendar month, filter sources, stage counts) | A small `Spinner` next to it, the `loading` prop of the control, or the old values dim |

- `useCachedCall` exposes `pending`, `refreshing` and `fetching`. Bind them, do not add a second loading flag.
- A quiet refresh of params already on screen shows nothing. The data is there and updates when the answer comes.
- Every failed request goes through `showError` (`src/data/notify.ts`): an error toast with the server's own message. `errorMessage` reads `messages` (the `_server_messages` of a `call()` error), or the text after the exception type of a `useCall` error, and strips the HTML. Never show `error.message` of a request error directly: it is the URL and the exception type. `useCachedCall` calls it for every endpoint. A card that has no data also shows the error inline. The same message within 4 seconds shows once.
- A request refused because the session ended (a logout in another tab, an expired session) is not shown as a permission error. `isSessionEnded` (`src/data/session.ts`) reads a `SessionExpired` error, or a 403 `PermissionError` while Frappe's `user_id` cookie is Guest or missing. `showError` then shows one toast, "Your session has ended. Log in again.", with a Log in button that opens `/login?redirect-to=<current page>`. The toast has a fixed id, so the requests that fail together show it once, and it stays until the user acts. `errorMessage` returns the same sentence, so an inline error ("Could not open this job") never shows the server's internal text. A logged-in user without a permission still gets the server's message.
- Do not catch an error and do nothing.
- Copy to the clipboard with `components/CopyButton.vue`: for 2 seconds the icon turns to a tick and its tooltip to "Copied" (a cross and "Could not copy" when the browser refuses), as frappe-ui's code block copy button does, with a short scale and fade, with no toast, so it works inside dialogs. It falls back to a text selection where the Clipboard API is missing (a plain-http site).

## Accessibility

- One `main` landmark on every page: `App.vue` gives `DesktopShell`'s content column (the page header and the page) `role="main"` and `id="main-content"`. A page does not add its own `<main>`.
- The first Tab stop is "Skip to content". It is hidden until it has focus, and it moves focus to the main landmark.
- The browser tab title is "<page> - NextHire" (`installPageTitle` in `src/data/pageTitle.ts`). The page name is the route's `meta.title`, or its sidebar label. A record page calls `useRecordTitle` with the loaded record's name: the Job page uses the job title and the Candidate page the candidate's name. The app name is `APP_NAME` in `constants.ts`.
- A button repeated on each row or card names its row in `aria-label`: "Remind <interviewer> about <candidate>" and "Nudge <candidate>" on Home, "Evaluation form for <type>" on Interview Type, "Send reminder to <person>" on the Candidate page, "Edit <skill>" in the evaluation form review. frappe-ui `Button` uses its `label` prop as the accessible name over `aria-label`, so such a button puts its visible text in the default slot.
- Text meets WCAG AA contrast (4.5 to 1). frappe-ui's `ink-gray-5` (about 3.8 to 1 on white) and `ink-amber-7` (about 3.6 to 1 on an amber badge) are too light, so `style.css` points both tokens at the next darker one (`--ink-gray-5: var(--ink-gray-6)`, `--ink-amber-7: var(--ink-amber-8)`, light and dark). This covers frappe-ui's own components too (tabs, Badge, NumberCard, list headers, Breadcrumbs). `ink-gray-4` (about 2.6 to 1) is not remapped, since frappe-ui uses it for disabled text and placeholders: the app does not use it for text.
- `components/RichTextField.vue` takes a required `label`. The editable area gets `role="textbox"`, `aria-multiline` and that label as `aria-label`, since a `<label>` cannot name an editable `div`. `RecordField.vue` passes the field label, so every Text Editor field of a Setup record dialog is named.

## Cards, skeletons and empty states

This follows the Helpdesk home page. A card never shows a blank area.

Every card has the surface of the frappe-ui chart card: `SectionCard` is a `ChartCard` (`frappe-ui/charts`), the same box as the KPI tiles (`NumberCard`), so cards match in light and dark mode. In dark mode this surface (`bg-surface-elevation-2`) is lighter than the page (`bg-surface-base`). A card that cannot use `SectionCard` copies the classes (`ScheduleCard`). The card sets `--nh-card-bg` to its color. A fill inside a card that must blend with it uses `var(--nh-card-bg,var(--surface-base))`, which is the page color outside a card: the `DataTable` sticky header, the `EmptyState` fade, the `AvatarStack` rings and the hole of the Hires by department donut. Never put `bg-surface-base` inside a card.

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

Every page calls its custom endpoints with `useCachedCall` (`src/data/call.ts`), through a page wrapper: `useDashboardCall`, `useHomeCall`, `useJobsCall`, `useCandidatesCall`. The rules below apply to all of them. `reload()` fetches the same params again quietly, for example after a bulk Open or Close, or after closing a task.

Settings apply at once, without a page reload:

- Calls with the same method and params share their answer: when one of them gets a newer answer (Settings reloads the Google status), every other one on screen shows it too.
- `refreshAll()` (`src/data/call.ts`) makes every call on screen fetch again, quietly. `saveSetting`, the Google Calendar actions (`data/integrations.ts`) and every Setup record action (`RecordDialog`) run it after they succeed, so a page that reads a setting through another endpoint (the Calendar reads "can send invites" from `get_events`) is up to date too. A new place that saves a setting or a Setup record runs it as well.

## Filters

Every list page (Jobs, Candidates, Staffing plans, the Setup pages) keeps its quick filters (search, and on Jobs the department and status menus, on Candidates the job and status menus, on Staffing plans the status menu) and has a Filter menu with every filter Desk's list view has for its doctype, so HR never needs the Desk list. The fields come from `next_hire.api.filters.get_filter_meta`; the rules copy Frappe's (`frappe/public/js/frappe/ui/filters/field_select.js` and `filter.js`), in `next_hire/utils.py`:

- **Fields**: the standard fields (ID, Created By, Created On, Last Updated On, Last Updated By, Assigned To, Tags, Liked By, Index, Document Status on a submittable doctype), every visible field with a value, and the visible child table fields as "Label (Table)" (key `Child Doctype.fieldname`). Hidden fields are left out, unlike Desk: a site hides the fields it replaced, and their labels repeat the visible ones. Comments (`_comments`) is left out: Frappe refuses a filter on it. A page leaves out fields it filters with its own parameter: the Candidates job and status. Its quick filters show as menu rows too (`useFilterRows`), so one place shows and clears every filter.
- **Operators**: Desk's conditions for the field type: Equals, Not Equals, Like, Not Like, In, Not In, Is (Set, Not Set), Greater Than, Less Than, Greater Than Or Equal To, Less Than Or Equal To, Between, Timespan, and the tree conditions on a Link to a tree doctype (Department, Company); Date and Datetime read Before, After, On or Before, On or After.
- **Values**: the operator picks the control: a timespan list, a date range, several values (`LinkMultiSelect` on a Link, `MultiSelect` on a Select), or the field's own control. A Datetime field picks a date and a time, which is compared as it is, as in Desk (On or Before 20 Sep 00:00 leaves out jobs changed later that day). A date without a time, as older links send it, means the whole day. Link pickers load 5 records and search the rest. The value control takes the rest of the row.
- The rows go to the server as `conditions`. The server checks each field and condition against the same lists (`field_filters`), so a URL edited by hand cannot filter on a level the user cannot read.
- Not Equals, Not In, Not Like, Less Than and Less Than Or Equal To keep the rows whose field is empty, as Desk does (`ifnull`). `frappe.get_list` does this on its own; a query built with `frappe.qb.get_query` (the counts in `list_count`, the Jobs rows) passes `db_query_compat=True` for it, so the rows, the count and Desk agree.
- A search box finds the text as typed: `%` and `_` in it are characters, not wildcards (`like_pattern` in `utils.py`).
- A department picker (Jobs, the Dashboard job table) loads 5 departments and searches the rest, never the whole list.

## Link fields

Every link field (`components/LinkCombobox.vue`) works as Frappe's: once a record is picked, an arrow button opens it in Next Hire (a job, a candidate, a staffing plan or a Setup record; `appRoute` in `data/links.ts`; User and Employee have no page, so no button), and the menu ends with "Create a new …" for a Setup doctype the user may create, which opens the record dialog and picks the new record once saved. Filter rows and toolbar pickers pass `:actions="false"`.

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
- A result, picked by click or Enter, opens the Candidate or Job page and closes the palette.

## Tables

Every data table (Jobs, Candidates, the Home jobs card, the Dashboard Job Pipeline card) uses `components/DataTable.vue`, built on `List` from `frappe-ui/list`:

- Columns are `{ key, label, width, align, minWidth? }`. `minWidth` (px) is the narrowest a column can be dragged, for content that must fit, such as the five rating stars (88px). A width saved narrower than that is raised to it. `width` is a grid track: a fixed size ("8rem") or `minmax(…, Nfr)` for a column that takes the free space. `min-table-width` keeps narrow windows scrolling sideways. The scroll box has `tabindex="0"`, so a keyboard user reaches it with Tab and the columns past the edge with the arrow keys.
- The table's minimum width is the sum of the columns' minimum widths, gaps and padding, plus the 32px checkbox of a `selectable` table (`tableMinWidth`). The Jobs table and the Dashboard Job Pipeline (with its 5 default stage columns) fit their box at 1440 x 900. A header cell shows its full label on hover, for a label cut short. It must never be narrower than its columns: the rows would overflow past the sticky header's background and show through it.
- A resized column gets exactly the width set. The spare width goes to the flexible (`fr`) columns not resized. When every flexible column was resized, the last of them stretches (`minmax(<width>, 1fr)`), so the rows always reach the table's right edge.
- Columns can be resized: drag the right edge of a header cell. The grip shows faint when the header cell is hovered, darker over the grip, and thicker while dragging. It uses `bg-surface-gray-*`: the frappe-ui preset has `outline-*` only for borders and `ink-*` only for text, so `bg-outline-*` and `bg-ink-*` classes do not exist. The column then has a fixed px width. Double-click the edge to reset it. With `storage-key`, widths are kept in this browser (`localStorage`, `next-hire:column-widths:v2:<key>`), in one shared ref per key (`columnWidths` in `data/columns.ts`), so a saved layout reads and sets them. Jobs and Candidates use `<key>:<layout>` while a layout is open. `frappe-ui/list` has no resizing of its own, so `DataTable` adds the handle.
- The header is sticky. Cells come from the `#cell` slot (`{ column, row }`), inside a `ListCell`. Cell content that must sit above the row's link (a badge with its own click, a button) takes `relative z-[1]`, never `z-10`: the sticky header is `z-10` and a cell at the same level scrolls over it.
- **Numbers are right-aligned, in every table.** A column of counts, amounts, days, sizes or averages takes `align: "right"`. A short visual that stands for a number, such as rating stars, takes `align: "center"`. Text, names, statuses and dates stay left. `DataTable` aligns the header, the cells and the skeleton bars, and gives right and center cells tabular figures. A plain `<table>` follows the same rule with `text-right` and `tabular-nums`.
- **Money is grouped as its currency writes numbers.** The API sends the currency's Frappe `number_format` (`utils.number_format`: the Currency's, else the site's), and the page shows the amount with `formatNumber` (`data/format.ts`): INR as 24,00,000, USD as 2,400,000. Do not use `toLocaleString`, which groups by the browser's language. The Candidate page's expected salary, the Job page's salary range and the Staffing Plans budget do this.
- `row-route` makes the whole row a link: a route object for an app page (a `RouterLink`), or a URL string (a plain link, used for Desk). The link covers the row (`absolute inset-0`), the `frappe-ui/list` pattern for rows with buttons. A button in a cell needs `class="relative"` to sit above it.
- Loading, empty and failed states draw skeleton rows under the real header. On a page they fill the table area. In a card, `skeleton-rows` matches the rows the card shows. A refresh dims the rows under a spinner.
- On Jobs and Candidates the route has `meta.fill`, so `App.vue` turns the shell's scroll area off and the page fills the height. The title, tabs and toolbar stay at the top, the rows scroll under the header, and the footer (`components/TableFooter.vue`, frappe-ui `ListFooter`) stays at the bottom with the page size, "Load More" and "N of M". M comes from the list's count endpoint after the rows load, and reads "1000+" past 1000, a button that loads the exact count. While anything loads, "Load More" and the page size are disabled.
- Lists load page by page with `usePagedCall` (`src/data/paged.ts`): the first page is a cached call, and each "Load More" or "Show more" asks for the next page with `offset` and appends it. No request asks for more than one page, because the endpoints cap a request at 100 rows (2500 for Jobs and Candidates, whose footer offers 20, 100, 500 and 2500).
- Back on a list (from a record it opened, with Back or the record's breadcrumb), it is as it was: the page size is in the URL, `usePagedCall` keeps the pages loaded past the first one for the page load (the newest 20 lists) and shows them under the cached first page, then reads them again one page length at a time, and `DataTable` scrolls back to where it was (by page URL). A new search, filter, sort or page size starts again from the first page.
- `ListFooter` uses `<Button>` without importing it, so `main.ts` registers frappe-ui `Button` globally.
- Totals show once: on the tabs (Jobs states, Candidates stages) and in the footer.
- The title block of a list page keeps its width (`shrink-0`, the title truncates at `max-w-md`), and the toolbar has no `min-w-0`: on a wide screen both share one row, and on a 13-inch screen the toolbar drops to its own full-width row instead of spilling over the title.
- Every list view has a Refresh button first in its toolbar (`components/RefreshButton.vue`, as in Frappe CRM): Jobs, Candidates (list and board) and the Job page's Candidates tab. It reloads the rows, their count and the totals above the list, and spins until every answer is in: `reload()` of `useCachedCall`, `usePagedCall` and `useListCount` returns a promise that settles with the next answer. `CandidatesTable` and `CandidateBoard` expose `reload()` for it.

## Pages

Page-specific UI (Home, Dashboard cards and charts, Jobs, Job, Candidates, Candidate, Calendar) is documented in each page's `README.md`, listed in [architecture.md](architecture.md#pages).

## Page status

| Route | Page | Status |
|---|---|---|
| `/` | pages/home/index.vue | Done. Every card reads its API. |
| `/dashboard` | pages/dashboard/index.vue | Done. Every card reads its API. Page date range; search, department filter and stage columns on the job pipeline table. |
| `/jobs` | pages/jobs/index.vue | Done |
| `/candidates` | pages/candidates/index.vue | Done. List and board |
| `/jobs/:name` | pages/job/index.vue | Pipeline, Hiring plan and Posting tabs |
| `/candidates/:name` | pages/candidate/index.vue | Overview, Documents, Interview, Evaluation and Activity tabs |
| `/staffing-plans` | pages/staffing-plans/index.vue | Done. List, and a dialog to create, edit, submit, cancel and delete a plan |
| `/setup/branches`, `skills`, `designations`, `interview-types`, `interview-questions`, `pipeline-templates`, `email-templates` | pages/setup/index.vue | Done. List with Desk's filters and sorts, and the record dialog |
| `/calendar` | pages/calendar/index.vue | Day, Week, Month and Agenda views, busy times of the panel and the candidate while scheduling, filters, Needs your action, the interview side panel, Schedule interview (panel, drag on the grid), Reschedule, Cancel and Remind the panel, and Scheduling links (interviews by what they need: a time, the panel's replies) |
| `/job-pipeline`, `/candidate-source`, `/time-to-hire` | pages/job-pipeline, pages/candidate-source, pages/time-to-hire | Done, from the Analytics boards: tiles, cards and tables per page, with the period, department and hiring manager filters (`components/analytics/AnalyticsHeader.vue`) |
| Record forms (the Setup dialogs) | components/setup/RecordDialog.vue | The form is built from the doctype meta like Desk's (`RecordFormBody` with `useRecordEditor`; `RecordField` draws each field type with its frappe-ui control; fields sit two to a row, and a field takes the whole row when it is wide (text area, editor, table) or would be alone in its row; `ruleHolds` in `data/records.ts` evaluates Desk's `depends_on`, `mandatory_depends_on` and `read_only_depends_on`; `fetchFrom` does Desk's fetch: when a Link changes, the fields whose `fetch_from` is "link.field" take that value from the linked record, on the form and in table rows, for example an Interview Type question's Skill). A child table (`RecordTable`) is Desk's grid: the In List View columns, `columns_width` wide, and, when a row has more fields than the grid shows, a chevron that opens all of them under it; Table MultiSelect shows chips. A read-only field is its frappe-ui control, disabled, everywhere (grid, row, form), so it looks the same across the app. `data/formScripts.ts` does what a doctype's Desk form fills as you type: on Staffing Plan, a designation's current employees and open jobs, Number of Positions (vacancies plus current employees), each row's Total Estimated Cost and the plan's budget. Code, HTML Editor, JSON and Markdown Editor fields use frappe-ui's code editor (`CodeField`, loaded on first use; html, json and markdown highlighting). CodeMirror fails when two copies of `@codemirror/state` load, so `vite.config.ts` pre-bundles the editor with its languages and dedupes the CodeMirror and Lezer packages; after changing them, delete `node_modules/.vite` and restart `yarn dev`. A Job Opening Stage table (pipeline templates) uses the job form's `StagesEditor` |
| Settings (a dialog, no route) | components/settings/AppSettings.vue | Account: Profile (the user's photo, first and last name and phone, saved on their User; email and designation read only) and Notifications (the Settings board's Notification channels: Email, always on; In-app notifications, the `enabled` of their stock Notification Settings, the same as Desk's; Slack notifications, shown off and disabled until the Slack integration is built; then a note that stage emails need nothing turned on and that feedback reminders are in Interviews; the footer reads "Only affects you"), both from `next_hire/api/account.py` and open to every user. Workspace: General (New window, stage emails, Closed statuses (the statuses that end a candidate's process), the outgoing email account and the default rejection reason), Jobs (the default pipeline template, job approval with its approval reminder and the still-needed check, the assignment stage with the status it sets and the reason for missed deadlines, and the careers site: its URL, the job page path and the referral parameter), Interviews (interview scheduling hours (Day starts, Day ends, Start times every), the candidate interview and booking link emails, Feedback alerts to the candidate's owner (Next Hire Settings), the HRMS interview reminder with its template and Remind before, and the feedback reminder with its template (HR Settings; the template shows even with the reminder off, since Remind sends it too)), Offers (offer expiry and the offer reminder template), Hiring stages (20 at a time with Show more, a search box past 20, add a stage with a description, edit a description in place, delete, which asks "Delete <stage>?" in the row first), Recruitment funnel (each step's `StagePicker` loads 20 stages on open and searches the rest on the server; stages another step has show disabled, with that step's name), Integrations (the user's Google Calendar, with Google's "G" served by Frappe (`GOOGLE_LOGO`): Connect runs the whole sign-in; the row opens its details: what syncs, Sync now, Open in Desk, Disconnect. When the site's Google Settings are not set up, or a sign-in fails, an alert links to Desk. The callback URL to add to the OAuth client's Authorized redirect URIs shows with a copy button: always for users who can set Google up, and until they connect for everyone else (to send to their administrator); and Appointments, a Frappe Appointment card with its own logo (served by frappe_appointment, `FRAPPE_APPOINTMENT_LOGO`): Installed, with appointment groups creating their Google Meet or Zoom links automatically, or Not installed, with what installing it adds), Match scoring (`ScoringPanel`, for users who can read Next Hire Settings: Score candidates with AI; Provider, Anthropic (Claude) or an OpenAI-compatible API, with Test connection (System Managers only), the API base URL (OpenAI-compatible only), the model (`claude-opus-5-5` to start with for Claude), the API key (never shown; empty keeps the saved key), the daily limit of model calls, Max tokens (Claude only: the most tokens Claude may use per candidate, thinking included) and how much the AI assessment counts (the provider and the API base URL are editable by System Managers only); Job fields sent and Candidate fields sent (`FieldListPicker`: chips in order and Add a field, a search over the fields that may be sent); What the model gets, the JSON with the picked labels; the footer's Cancel and Save changes; while it is on, "API calls today: N of M" from `get_scoring`). Each panel has one title. Each panel has a header and scrolling body with 24px side padding (`SettingsPage`, in place of frappe-ui `SettingsHeader` and `SettingsBody`), titled sections (`SettingsSection`), label-above fields (`SettingsField`; pass `group` when the control holds several buttons, such as a rich text editor or tab buttons, because a browser sends every click inside a `<label>` to its first button) and a footer with Cancel and Save changes, which shows "Unsaved changes" while there are edits (`SettingsFooter`). Hiring stages saves each change right away, so it has no footer. On phones, fields take one column and table rows stack (stage name over its description, step name over its stages). Settings in the app menu at the top of the sidebar opens it for every user: Profile, Notifications and Integrations for all; General, Jobs, Interviews, Offers, Hiring stages, Recruitment funnel and Match scoring for users who can read Next Hire Settings (see [access control](access-control.md)). `openSettings(tab)` opens it at a panel from a page |
| Any route the user cannot read | NoAccess.vue, shown by `App.vue` at the same URL | Done |

## Border radius

frappe-ui uses a numbered radius scale: `rounded-1` (4px) to `rounded-9`, plus `rounded-none` and `rounded-full`. The old names `rounded`, `rounded-sm`, `rounded-md`, `rounded-lg` and `rounded-xl` do not exist. Tailwind drops them without an error, and the element renders with square corners.

Rule: cards, panels, table rows, board columns and board cards use `rounded-4` (8px), the radius CRM and Helpdesk cards have. Small marks inside them use `rounded-1` or `rounded-2`. `rounded-full` is for avatars, dots and bars only. Do not use `rounded-5` and above, or an arbitrary value such as `rounded-[10px]`. frappe-ui components keep their own corners.

When you copy markup from Frappe CRM or Helpdesk, map the old names: `rounded` → `rounded-1`, `sm` → `1`, `md` → `3`, `lg` → `4`. Larger old names also become `rounded-4`.

## Typography

- Use the frappe-ui type scale as it is: `text-xs` to `text-xl` for UI text, `text-p-*` for paragraphs, and the weights `font-medium` and `font-semibold`. The scale sets line height and letter spacing, so do not add `leading-*` or `tracking-*`, and do not use `font-bold`.
- A page title is an `h1` in `text-xl font-semibold`. Section and card titles are `text-base font-medium`.
- A page that lists one doctype's records (Setup pages, Staffing Plan) is named exactly as the doctype, as Desk names it: "Branch", not "Branches"; "Interview Type", not "Interview types". The sidebar, title, New button, search box, empty state and record dialog all read the doctype, with no separate label.
- A large number is `text-3xl font-semibold` (Dashboard KPIs, the evaluation score) and never larger.

## Board

frappe-ui has no Kanban component. The Candidates board (`components/candidates/CandidateBoard.vue`, `BoardColumn.vue`) copies the markup of CRM's `KanbanView`: a `w-72` column with a subtle `bg-surface-gray-1` fill (from the design board) that turns `bg-surface-gray-2` on hover and while a card is dragged over it, and cards (`rounded-4 border border-outline-gray-1 bg-surface-elevation-2`, a darker border and `shadow-sm` on hover, as on the board; `elevation-2` instead of the board's `elevation-1`, which in dark mode is the same color as the column) with a divider above the footer. The job on a card is a frappe-ui `Badge`.

## Icons

frappe-ui draws icons from `lucide-<name>` CSS classes. The Tailwind plugin makes a class only when it finds the name in a scanned file. Keep icon names as full string literals in `src/` (for example in `meta.nav` in `router.ts`), so the scan finds them. If you send an icon name from Python, add that file to `content` in `tailwind.config.js`.

## Linting

`no-undef` is off in `eslint.config.js`, as typescript-eslint advises. It does not know the DOM types and globals (`MouseEvent`, `HTMLElement`, `setTimeout`) in `.vue` files, and `vue-tsc` already reports undefined names.

## Type checking

`src/env.d.ts` must not declare `module '*.vue'`. `vue-tsc` types `.vue` files without it. The shim also breaks `frappe-ui/experimental`: its legacy ListView files expect to have no types, and the shim gives them types.

## Rules

- Use frappe-ui components first, as frappe-ui ships them. Use Tailwind only for layout.
- Right-align every number in a table (see Tables).
- Keep corners at `rounded-4` or less (see Border radius) and type on the frappe-ui scale (see Typography).
- Every link to Desk opens in a new tab: `target="_blank" rel="noopener"` on an `<a>`, `window.open(url, "_blank", "noopener")` in code. A frappe-ui `Button` with `href` already does it. Build the URL with `deskUrl` (`src/data/desk.ts`).
- Use the frappe-ui default variants: a `Button` without `variant` (subtle gray) beside the default `TextInput`, `Select` and `Combobox`. Only the page's main action is `variant="solid"`. Do not use `outline`, even where a design board draws it.
- Every filter and button in a toolbar has the same subtle background: search, menus (job, Filter, Sort), view switches and quick filters such as Overdue. A quick filter is a `Button` toggle: subtle gray when off, the same subtle variant with a theme (for example red) when on, with `aria-pressed`.
- A page header's More menu (the "…" `Dropdown`) is its last item, after the main action, and has the default subtle background, not `ghost`.
- Do not set `type="search"` on a `TextInput`. Chrome and Safari then draw their own clear button (a blue ×) that does not match frappe-ui.
- Use design tokens such as `text-ink-gray-8` and `bg-surface-base`. Do not hardcode colors or spacing. The logo is the only exception.
- Load data with `useCall`, `useList` or `useDoc` from frappe-ui.
