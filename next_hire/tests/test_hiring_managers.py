# Run on a test site (the tests change jobs' hiring managers, rolled back after each):
#   bench --site <test-site> run-tests --module next_hire.tests.test_hiring_managers

import frappe
from frappe.tests import IntegrationTestCase

from next_hire.constants import HIRING_MANAGERS_FIELD, JOB_HIRING_MANAGER, JOB_OPENING
from next_hire.patches import move_hiring_managers


class TestMoveHiringManagers(IntegrationTestCase):
	def setUp(self):
		if not frappe.db.has_column(JOB_OPENING, "custom_nh_hiring_manager"):
			self.skipTest("The site never had the single Hiring Manager field")
		self.job = frappe.db.get_value(JOB_OPENING, {}, "name")
		self.user = frappe.db.get_value("User", {"enabled": 1, "name": ["!=", "Guest"]}, "name")
		table = frappe.qb.DocType(JOB_OPENING)
		frappe.qb.update(table).set(table.custom_nh_hiring_manager, self.user).where(
			table.name == self.job
		).run()

	def managers(self) -> list[str]:
		return frappe.get_all(
			JOB_HIRING_MANAGER,
			filters={"parent": self.job, "parenttype": JOB_OPENING, "parentfield": HIRING_MANAGERS_FIELD},
			pluck="user",
		)

	def test_the_old_manager_becomes_the_list(self):
		frappe.db.delete(JOB_HIRING_MANAGER, {"parent": self.job, "parenttype": JOB_OPENING})
		move_hiring_managers.execute()
		self.assertEqual(self.managers(), [self.user])

	def test_running_again_adds_nothing(self):
		frappe.db.delete(JOB_HIRING_MANAGER, {"parent": self.job, "parenttype": JOB_OPENING})
		move_hiring_managers.execute()
		move_hiring_managers.execute()
		self.assertEqual(self.managers(), [self.user])

	def test_a_job_with_a_list_keeps_it(self):
		other = frappe.db.get_value("User", {"enabled": 1, "name": ["not in", ["Guest", self.user]]}, "name")
		frappe.db.delete(JOB_HIRING_MANAGER, {"parent": self.job, "parenttype": JOB_OPENING})
		frappe.get_doc(
			{
				"doctype": JOB_HIRING_MANAGER,
				"parent": self.job,
				"parenttype": JOB_OPENING,
				"parentfield": HIRING_MANAGERS_FIELD,
				"idx": 1,
				"user": other,
			}
		).db_insert()
		move_hiring_managers.execute()
		self.assertEqual(self.managers(), [other])
