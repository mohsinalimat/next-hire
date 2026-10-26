# Run on a test site:
#   bench --site <test-site> run-tests --module next_hire.tests.test_frappe_appointment

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from next_hire.api import filters, records
from next_hire.constants import APPOINTMENT_GROUP, INTERVIEW_TYPE
from next_hire.integrations import frappe_appointment


class TestFrappeAppointment(IntegrationTestCase):
	def test_providers_map_to_meeting_types(self):
		self.assertEqual(frappe_appointment.meeting_type("Google Meet"), "google_meet")
		self.assertEqual(frappe_appointment.meeting_type("Zoom"), "zoom")
		self.assertEqual(frappe_appointment.meeting_type("Custom"), "link")
		self.assertIsNone(frappe_appointment.meeting_type("None"))
		self.assertIsNone(frappe_appointment.meeting_type(None))

	def test_nothing_shows_without_the_app(self):
		with patch.object(frappe_appointment, "installed", return_value=False):
			self.assertEqual(frappe_appointment.app_doctypes(), ())
			self.assertFalse(frappe_appointment.is_booked(frappe._dict(custom_appointment_group="any")))
			with self.assertRaises(frappe.PermissionError):
				records._check_doctype(APPOINTMENT_GROUP)
			with self.assertRaises(frappe.PermissionError):
				filters.get_filter_meta(APPOINTMENT_GROUP)
			# A plain Event is left alone.
			frappe_appointment.link_booking(frappe._dict(custom_appointment_group="any"))

	def test_an_interview_keeps_one_event(self):
		# Only the rows matter here: the interview name is not looked up.
		interview = "nh-test-interview"
		names = []
		for _ in range(3):
			doc = frappe.get_doc(
				{
					"doctype": "Event",
					"subject": "nh-test",
					"starts_on": "2026-10-27 10:00:00",
					"event_type": "Private",
					"reference_doctype": "Interview",
					"reference_docname": interview,
				}
			)
			doc.set_new_name()
			doc.creation = doc.modified = frappe.utils.now_datetime()
			doc.db_insert()
			names.append(doc.name)
		frappe_appointment._drop_other_events(interview, names[-1])
		left = frappe.get_all(
			"Event", filters={"reference_doctype": "Interview", "reference_docname": interview}, pluck="name"
		)
		self.assertEqual(left, [names[-1]])

	def test_backfill_leaves_interview_times(self):
		if not frappe_appointment.installed():
			self.skipTest("frappe_appointment is not installed")
		with patch.object(frappe_appointment, "_set_interview_time") as set_time:
			frappe_appointment.link_existing_bookings()
		set_time.assert_not_called()

	def test_booking_pages_have_a_filter_menu(self):
		if not frappe_appointment.installed():
			self.skipTest("frappe_appointment is not installed")
		for doctype in frappe_appointment.app_doctypes():
			self.assertIn("fields", filters.get_filter_meta(doctype))

	def test_scheduler_link_keeps_another_tools_link(self):
		if not frappe_appointment.installed():
			self.skipTest("frappe_appointment is not installed")
		calendly = "https://calendly.com/acme/interview"
		options = frappe_appointment.booking_page_options(calendly)
		self.assertEqual(options[0], calendly)
		# An encoded saved link to a listed page replaces it, so the page shows once.
		first = frappe_appointment.booking_page_options(None)[0]
		encoded = first.replace("|", "%7C")
		with_encoded = frappe_appointment.booking_page_options(encoded)
		self.assertEqual(len(with_encoded), len(options) - 1)
		self.assertIn(encoded, with_encoded)
		self.assertTrue(all(url.startswith("http") for url in options))
		form = records.get_record_form(INTERVIEW_TYPE)
		field = next(f for f in form["fields"] if f.get("fieldname") == records.SCHEDULER_LINK)
		self.assertEqual(field["fieldtype"], "Select")
