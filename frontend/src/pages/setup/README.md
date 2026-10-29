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
- A Time field is frappe-ui's `TimePicker` (every 15 minutes; any time can be typed), as in User Appointment Availability's slots. A Duration field picks a length from 5 minutes to 8 hours, as in an Appointment Group's Duration For Event; the list shows it as "45 min" or "1 h 30 min".
- An Interview Type whose Scheduler Link is a booking page shows a note while its Interviewers and the page's members differ (`components/BookingPanelNote.vue`, `calendar.get_booking_panel_check`): a booking invites only the members, and free times count only the mandatory ones. A job's Stages tab shows the same note under a stage's Interview Type.
- Each route keys its component (`App.vue`), so moving between Setup pages mounts a fresh page.
- Interview types has an Evaluation form column for users who may edit Interview Types: its button (above the row's link) opens `components/evaluation/FormSetupDialog.vue` for that type, the same Skills, Questions and Review steps as the Evaluate modal, so a form can be made before any interview of the type exists (`evaluationForm` on the page in `data/setup.ts`).
