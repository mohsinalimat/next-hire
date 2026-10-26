"""frappe_appointment: candidate self-booking and Zoom, when that app is installed.

Next Hire works without it. With it:

- Booking pages (Appointment Group) and interviewer availability (User Appointment
  Availability) are Setup pages (`app_doctypes`). frappe_appointment's own permissions
  apply: Next Hire adds none. Booking pages create their own meeting links (Google Meet,
  Zoom); Next Hire creates none.
- Interview Type's Scheduler Link picks a booking page (`booking_page_options`).
- A slot a candidate books sets the Interview's date and times, and its Event gets the
  stock link to the Interview (`link_booking`), so the Calendar shows it like an
  interview HR scheduled.

Next Hire never writes frappe_appointment's own fields (`custom_meeting_provider`,
`custom_meet_link`, `custom_meet_data`): they drive its Zoom and Google calls.
"""

from urllib.parse import unquote

import frappe
from frappe.utils import get_datetime, get_time, get_url, getdate

from next_hire.constants import (
	APPOINTMENT_GROUP,
	BOOKING_PAGE_ROUTE,
	EVENT,
	FRAPPE_APPOINTMENT,
	INTERVIEW,
	USER_APPOINTMENT_AVAILABILITY,
)

# The doctypes Next Hire shows when frappe_appointment is installed.
BOOKING_DOCTYPES = (APPOINTMENT_GROUP, USER_APPOINTMENT_AVAILABILITY)
# frappe_appointment's meeting providers, as Next Hire's meeting types.
PROVIDER_TYPES = {"Google Meet": "google_meet", "Zoom": "zoom", "Custom": "link"}
# Event fields frappe_appointment adds that Next Hire reads.
EVENT_FIELDS = (
	"custom_meeting_provider",
	"custom_meet_link",
	"custom_appointment_group",
	"custom_user_calendar",
)
# Rolls back a failed booking link without touching the booking itself.
LINK_SAVEPOINT = "next_hire_link_booking"
# Booking pages the Scheduler Link picker lists.
MAX_BOOKING_PAGES = 200


def installed() -> bool:
	return FRAPPE_APPOINTMENT in frappe.get_installed_apps()


def app_doctypes() -> tuple[str, ...]:
	"""frappe_appointment's doctypes Next Hire shows, when it is installed."""
	return BOOKING_DOCTYPES if installed() else ()


def booking_page_url(group: str) -> str:
	"""A booking page's public link."""
	return get_url(f"{BOOKING_PAGE_ROUTE}{group}")


def booking_page_options(current: str | None) -> list[str]:
	"""The links of the booking pages the user can read, for Interview Type's Scheduler
	Link. A current link to another tool (Calendly, say) stays as the first choice."""
	urls = [
		booking_page_url(name)
		for name in frappe.get_list(
			APPOINTMENT_GROUP, pluck="name", order_by="name asc", limit=MAX_BOOKING_PAGES
		)
	]
	if not current:
		return urls
	# A saved link may encode the name ("assignment-%7C-python-interview"): it is the
	# same page, kept as saved so the choice shows once.
	same = next((url for url in urls if unquote(url) == unquote(current)), None)
	if same:
		return [current if url == same else url for url in urls]
	return [current, *urls]


def meeting_type(provider: str | None) -> str | None:
	"""Next Hire's meeting type for a frappe_appointment provider."""
	return PROVIDER_TYPES.get(provider or "")


def is_booked(event) -> bool:
	"""An Event frappe_appointment made from a booking page (an Appointment Group or a
	user's own page). It moves and cancels its Zoom meeting and sends its own emails."""
	return bool(installed() and (event.get("custom_appointment_group") or event.get("custom_user_calendar")))


def link_booking(doc, method=None) -> None:
	"""Event hook: a booked Event that frappe_appointment's link table ties to an
	Interview gets the stock link to it (`reference_doctype`), and the Interview gets the
	Event's date and times, also when the candidate reschedules on the booking page.

	An Interview keeps one Event: an older Event of the Interview (one HR scheduled, or
	an earlier booking) is deleted, so its invite is cancelled and only the booked time
	stands.

	Booking runs as the candidate (Guest), so the Interview is saved without permission
	checks, as careers' booking webhook did. A failure is rolled back to before this
	hook, logged and never raised or shown: the booking must not fail because of Next
	Hire."""
	if not is_booked(doc):
		return
	interview = _booked_interview(doc)
	if not interview or not frappe.db.exists(INTERVIEW, interview):
		return
	frappe.db.savepoint(LINK_SAVEPOINT)
	try:
		if (doc.reference_doctype, doc.reference_docname) != (INTERVIEW, interview):
			_drop_other_events(interview, doc.name)
			doc.db_set(
				{"reference_doctype": INTERVIEW, "reference_docname": interview}, update_modified=False
			)
		_set_interview_time(interview, doc)
	except Exception:
		frappe.db.rollback(save_point=LINK_SAVEPOINT)
		frappe.clear_last_message()
		frappe.log_error(f"Next Hire could not link booked Event {doc.name} to Interview {interview}")


def _booked_interview(event) -> str | None:
	"""The Interview frappe_appointment's link table ties the booked Event to."""
	return next(
		(
			row.reference_docname
			for row in event.get("custom_doctype_link_with_event") or []
			if row.reference_doctype == INTERVIEW
		),
		None,
	)


def _drop_other_events(interview: str, keep: str) -> None:
	"""Delete the Interview's other Events: their invites are cancelled (Frappe, or
	frappe_appointment for its Zoom meeting), and the booked Event is the one left."""
	for name in frappe.get_all(
		EVENT,
		filters={"reference_doctype": INTERVIEW, "reference_docname": interview, "name": ["!=", keep]},
		pluck="name",
	):
		frappe.delete_doc(EVENT, name, ignore_permissions=True)


def _set_interview_time(interview: str, event) -> None:
	doc = frappe.get_doc(INTERVIEW, interview)
	if doc.docstatus != 0:
		return
	start = get_datetime(event.starts_on)
	end = get_datetime(event.ends_on or event.starts_on)
	if (
		doc.scheduled_on
		and doc.from_time
		and doc.to_time
		and getdate(doc.scheduled_on) == start.date()
		and get_time(doc.from_time) == start.time()
		and get_time(doc.to_time) == end.time()
	):
		return
	doc.update({"scheduled_on": start.date(), "from_time": start.time(), "to_time": end.time()})
	doc.flags.ignore_permissions = True
	doc.save()


def link_existing_bookings() -> int:
	"""Link the Events booked before this integration to their Interviews. Runs after
	each migrate. Only the stock link is set, on the newest booked Event of each Interview
	that has no linked Event yet. The Interview's date and times are left as they are:
	HR may have moved it after the booking. Returns how many it linked."""
	if not installed():
		return 0
	rows = frappe.get_all(
		"Event DocType Link",
		filters={"parenttype": EVENT, "reference_doctype": INTERVIEW},
		fields=["parent", "reference_docname"],
	)
	events = {
		row.name: row
		for row in frappe.get_all(
			EVENT,
			filters={"name": ["in", list({row.parent for row in rows}) or [""]]},
			fields=["name", "creation", "reference_doctype", *EVENT_FIELDS],
		)
	}
	linked_already = set(
		frappe.get_all(
			EVENT,
			filters={
				"reference_doctype": INTERVIEW,
				"reference_docname": ["in", list({row.reference_docname for row in rows}) or [""]],
			},
			pluck="reference_docname",
		)
	)
	newest: dict[str, frappe._dict] = {}
	for row in rows:
		event = events.get(row.parent)
		if not event or not (event.custom_appointment_group or event.custom_user_calendar):
			continue
		if row.reference_docname in linked_already:
			continue
		if row.reference_docname not in newest or event.creation > newest[row.reference_docname].creation:
			newest[row.reference_docname] = event
	linked = 0
	for interview, event in newest.items():
		try:
			if frappe.db.exists(INTERVIEW, interview):
				frappe.db.set_value(
					EVENT,
					event.name,
					{"reference_doctype": INTERVIEW, "reference_docname": interview},
					update_modified=False,
				)
				linked += 1
		except Exception:
			frappe.log_error(f"Next Hire could not link booked Event {event.name} to Interview {interview}")
	return linked
