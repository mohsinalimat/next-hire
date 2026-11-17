# Run on a test site:
#   bench --site <test-site> run-tests --module next_hire.tests.test_calendar_push

import frappe
from frappe.tests import IntegrationTestCase

from next_hire.constants import EVENT
from next_hire.integrations import calendar_push
from next_hire.tests.test_invite_replies import candidate, make_event


def pulled(event_name: str, **changes):
	"""The Event as Frappe's pull from Google saves it: the stored Event, with Google's
	values set on it."""
	doc = frappe.get_doc(EVENT, event_name)
	doc._doc_before_save = frappe.get_doc(EVENT, event_name)
	doc.update(changes)
	return doc


class TestCalendarPush(IntegrationTestCase):
	def setUp(self):
		self.event = make_event(
			"nh-int-push",
			[candidate()],
			sync_with_google_calendar=1,
			repeat_on="",
			ends_on="2026-10-27 10:30:00",
		)

	def test_unchanged_save_is_not_sent(self):
		# Frappe's pull turns an empty repeat_on ("") into None: nothing Google shows changed.
		doc = pulled(self.event.name, repeat_on=None)
		calendar_push.hold_unchanged_push(doc)
		self.assertEqual(doc.sync_with_google_calendar, 0)

		frappe.db.set_value(EVENT, doc.name, "sync_with_google_calendar", 0, update_modified=False)
		calendar_push.release_push(doc)
		self.assertEqual(doc.sync_with_google_calendar, 1)
		self.assertEqual(frappe.db.get_value(EVENT, doc.name, "sync_with_google_calendar"), 1)

	def test_changed_time_is_sent(self):
		doc = pulled(self.event.name, starts_on="2026-10-27 11:00:00")
		calendar_push.hold_unchanged_push(doc)
		self.assertEqual(doc.sync_with_google_calendar, 1)

	def test_new_guest_is_sent(self):
		doc = pulled(self.event.name)
		doc.append("event_participants", {"reference_doctype": "User", "email": "nh-panel@example.com"})
		calendar_push.hold_unchanged_push(doc)
		self.assertEqual(doc.sync_with_google_calendar, 1)

	def test_other_events_are_left_alone(self):
		frappe.db.set_value(EVENT, self.event.name, "reference_doctype", None, update_modified=False)
		doc = pulled(self.event.name)
		calendar_push.hold_unchanged_push(doc)
		self.assertEqual(doc.sync_with_google_calendar, 1)

	def test_release_without_hold_does_nothing(self):
		frappe.db.set_value(EVENT, self.event.name, "sync_with_google_calendar", 0, update_modified=False)
		calendar_push.release_push(frappe.get_doc(EVENT, self.event.name))
		self.assertEqual(frappe.db.get_value(EVENT, self.event.name, "sync_with_google_calendar"), 0)
