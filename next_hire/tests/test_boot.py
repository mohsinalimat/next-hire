from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase, set_user

from next_hire.constants import APP_DOCTYPES, GUEST, INTERVIEW, USER
from next_hire.www.next_hire import get_boot, has_app_access


def make_user(email: str, roles: list[str]) -> str:
	if not frappe.db.exists(USER, email):
		frappe.get_doc(
			{"doctype": USER, "email": email, "first_name": email.split("@")[0], "send_welcome_email": 0}
		).insert(ignore_permissions=True)
	user = frappe.get_doc(USER, email)
	user.set("roles", [])
	user.add_roles(*roles)
	return email


def permitted(user: str, ptype: str) -> list[str]:
	return [doctype for doctype in APP_DOCTYPES if frappe.has_permission(doctype, ptype, user=user)]


class TestBoot(IntegrationTestCase):
	def setUp(self):
		# get_csrf_token needs a request session, which tests do not have.
		patcher = patch("next_hire.www.next_hire.get_csrf_token", return_value="test-token")
		patcher.start()
		self.addCleanup(patcher.stop)

	def test_guest_gets_no_permissions(self):
		with set_user(GUEST):
			boot = get_boot()
		self.assertEqual(boot["user"], GUEST)
		self.assertNotIn("can_read", boot)

	def test_boot_lists_match_frappe_permissions(self):
		for email, roles in (
			("nh-recruiter@example.com", ["HR User"]),
			("nh-interviewer@example.com", ["Interviewer"]),
		):
			user = make_user(email, roles)
			with set_user(user):
				boot = get_boot()
			self.assertEqual(boot["can_read"], permitted(user, "read"), email)
			self.assertEqual(boot["can_create"], permitted(user, "create"), email)

	def test_interviewer_has_app_access(self):
		user = make_user("nh-interviewer@example.com", ["Interviewer"])
		with set_user(user):
			self.assertTrue(has_app_access())
			self.assertIn(INTERVIEW, get_boot()["can_read"])

	def test_website_user_has_no_app_access(self):
		# A user without desk roles is a Website User, whatever the doctype permissions say.
		user = make_user("nh-website-user@example.com", [])
		with set_user(user):
			self.assertFalse(has_app_access())

	def test_desk_user_without_entry_permission_has_no_app_access(self):
		user = make_user("nh-employee@example.com", ["Employee"])
		with set_user(user), patch("next_hire.www.next_hire.frappe.has_permission", return_value=False):
			self.assertFalse(has_app_access())
