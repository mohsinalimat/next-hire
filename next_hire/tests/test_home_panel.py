# Run on a test site:
#   bench --site <test-site> run-tests --module next_hire.tests.test_home_panel

import frappe
from frappe.tests import IntegrationTestCase, set_user

from next_hire.api import home
from next_hire.constants import INTERVIEW, JOB_APPLICANT
from next_hire.tests.test_boot import make_user
from next_hire.utils import is_hr_staff


class TestHomeForPanelMembers(IntegrationTestCase):
	def test_hr_staff_is_a_role_check(self):
		staff = make_user("nh-home-hr@example.com", ["HR User"])
		panel = make_user("nh-home-panel@example.com", ["Interviewer"])
		self.assertTrue(is_hr_staff(staff))
		self.assertFalse(is_hr_staff(panel))

	def test_panel_member_gets_their_own_home(self):
		user = make_user("nh-home-panel@example.com", ["Interviewer"])
		with set_user(user):
			summary = home.get_summary()
			for key in ("open_jobs", "new_applicants", "applicants_since_yesterday", "offers_out", "hires"):
				self.assertIsNone(summary[key], key)
			# On no panel: nothing, whatever the role may read.
			self.assertEqual(summary["interviews_today"], 0)
			self.assertEqual(home.get_interviews("week")["rows"], [])
			self.assertEqual(home.get_evaluations()["rows"], [])
			feedback = home.get_pending_feedback()
			self.assertEqual(feedback["rows"], [])
			self.assertFalse(feedback["can_remind"])
			if frappe.has_permission(JOB_APPLICANT, "read"):
				self.assertEqual(home.get_applicants_to_review()["rows"], [])
			else:
				with self.assertRaises(frappe.PermissionError):
					home.get_applicants_to_review()

	def test_panel_member_cannot_remind(self):
		user = make_user("nh-home-panel@example.com", ["Interviewer"])
		interview = frappe.db.get_value(INTERVIEW, {"docstatus": 0}, "name")
		if not interview:
			self.skipTest("No Interview on this site")
		with set_user(user), self.assertRaises(frappe.PermissionError):
			home.remind_feedback(interview, "someone@example.com")
