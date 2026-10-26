# Setup pages

The records a job needs, one page each, under Setup in the sidebar: Branches, Skills, Designations, Interview types, Interview questions, Pipeline templates, Email templates and Rejection reasons (each with an optional email template; Reject sends it, else the rejection email of Settings) (`SETUP_PAGES` in `src/data/setup.ts`; Staffing plans has its own page, under Planning). Rules that apply to every page are in [docs/architecture.md](../../../../docs/architecture.md) and [docs/frontend.md](../../../../docs/frontend.md).

With frappe_appointment installed, a Frappe Appointment section adds Appointment groups (Appointment Group, the booking pages candidates book on) and Appointment availability (User Appointment Availability), named as frappe_appointment names them, listed and edited the same way under its permissions (`integrations/frappe_appointment.py`). Interview type's Scheduler Link then picks one of the appointment groups; a link to another tool stays as a choice.

Routes: `/setup/<path>`, all with `index.vue`; the route's `meta.setup` names the doctype. A page shows for users who can read its doctype (the boot data lists them in `APP_DOCTYPES`).

## API

`next_hire.api.records`: `get_records(doctype, search, conditions, sort, order, limit, offset)` returns one page, with a `status` Select first (Desk's status indicator) and the In List View fields, at most 4, as `columns`; `get_records_count` counts the same filters after the rows load. The form, save, delete, submit and cancel are in [docs/architecture.md](../../../../docs/architecture.md) (`records.py`).

## Frontend

- Header: "Setup" (the section) and New <record> for users who can create one. The page's own name is the title on the left of the toolbar row.
- Under it search (`?q=`, part of the ID or title), then Refresh, Filter (every field Desk's filter offers) and Sort (Last Updated On, Created On, ID) ([docs/frontend.md](../../../../docs/frontend.md#filters)).
- Columns: Name (the title, with the ID under it when they differ), the list view fields (without the field a doctype is named after, which is the Name), Last updated. The footer has the page sizes, Load More and the count.
- A row opens the record in `components/setup/RecordDialog.vue`; `?open=<name>` opens it from a link and then leaves the URL. A row's link keeps the page's query (search, filters, sort), so opening and closing a record leaves the list as it was; Staffing plans does the same. The form follows the doctype meta as Desk does: child tables show Desk's grid columns, with a row's other fields one click away; code and HTML fields use frappe-ui's code editor; a pipeline template's stages use the job form's stage editor.
- The same form opens a record that has no page of its own in place: `openRecord(doctype, name, onChanged)` (`data/recordDialog.ts`) fills the app's one `RecordDialogHost` (mounted in `App.vue`). Home's offers and ToDos and the Candidate page's offers use it. Interviews, feedback and offers have no list page: they come from the hiring flow and open where HR works with them (see [docs/frontend.md](../../../../docs/frontend.md#app-shell)).
- An Attach field uploads a private file with frappe-ui's `FileUploader` (`AttachField`). A Color field is a text box.
- Each route keys its component (`App.vue`), so moving between Setup pages mounts a fresh page.
