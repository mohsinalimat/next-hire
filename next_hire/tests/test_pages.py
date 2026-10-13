# Run every test in this file, on a test site (the tests create users):
#   bench --site <test-site> run-tests --module next_hire.tests.test_pages

from datetime import date, datetime, timedelta

import frappe
from frappe.tests import IntegrationTestCase, set_user

from next_hire.api import candidates, home, jobs
from next_hire.constants import JOB_APPLICANT, JOB_OPENING
from next_hire.tests.test_boot import make_user

# Endpoints that need no arguments, with the doctype each one checks first.
READ_ENDPOINTS = (
	(home.get_interviews, "Interview"),
	(home.get_applicants_to_review, JOB_APPLICANT),
	(home.get_tasks, "ToDo"),
	(home.get_offers, "Job Offer"),
	(home.get_pending_feedback, "Interview"),
	(home.get_evaluations, "Interview"),
	(jobs.get_summary, JOB_OPENING),
	(jobs.get_jobs, JOB_OPENING),
	(candidates.get_candidates, JOB_APPLICANT),
	(candidates.get_stages, JOB_APPLICANT),
	(candidates.get_job_options, JOB_APPLICANT),
)


class TestPageAccess(IntegrationTestCase):
	def test_every_endpoint_answers_a_recruiter(self):
		user = make_user("nh-pages-recruiter@example.com", ["HR User"])
		with set_user(user):
			for endpoint, _doctype in READ_ENDPOINTS:
				self.assertIsNotNone(endpoint(), endpoint.__name__)
			self.assertIsNotNone(home.get_summary())

	def test_user_without_read_is_refused(self):
		user = make_user("nh-pages-nobody@example.com", [])
		with set_user(user):
			for endpoint, doctype in READ_ENDPOINTS:
				if frappe.has_permission(doctype, "read"):
					continue
				with self.assertRaises(frappe.PermissionError, msg=endpoint.__name__):
					endpoint()

	def test_summary_leaves_out_numbers_the_user_cannot_read(self):
		user = make_user("nh-pages-nobody@example.com", [])
		with set_user(user):
			summary = home.get_summary()
			for key, doctype in (
				("open_jobs", JOB_OPENING),
				("new_applicants", JOB_APPLICANT),
				("interviews_this_week", "Interview"),
				("offers_out", "Job Offer"),
				("overdue_tasks", "ToDo"),
			):
				if not frappe.has_permission(doctype, "read"):
					self.assertIsNone(summary[key], key)

	def test_unknown_arguments_are_refused(self):
		with self.assertRaises(frappe.ValidationError):
			jobs.get_jobs(state="draft")
		with self.assertRaises(frappe.ValidationError):
			jobs.get_jobs(sort="priority")
		with self.assertRaises(frappe.ValidationError):
			candidates.get_candidates(sort="match")
		with self.assertRaises(frappe.ValidationError):
			home.get_interviews(when="tomorrow")

	def test_page_size_is_capped(self):
		self.assertLessEqual(len(jobs.get_jobs(limit=10_000)["rows"]), 100)
		self.assertLessEqual(len(candidates.get_candidates(limit=10_000)["rows"]), 100)


class TestPageHelpers(IntegrationTestCase):
	def test_calendar_week_runs_monday_to_sunday(self):
		week = home._calendar_week(date(2026, 10, 14))
		self.assertEqual((week.start, week.end), (date(2026, 10, 12), date(2026, 10, 18)))

	def test_interview_ends_after_its_end_time(self):
		now = datetime(2026, 10, 12, 12, 0)
		self.assertTrue(home._ended(frappe._dict(scheduled_on=date(2026, 10, 11), to_time=None), now))
		self.assertTrue(home._ended(frappe._dict(scheduled_on=date(2026, 10, 12), to_time="11:30:00"), now))
		self.assertFalse(home._ended(frappe._dict(scheduled_on=date(2026, 10, 12), to_time="12:30:00"), now))
		self.assertFalse(home._ended(frappe._dict(scheduled_on=date(2026, 10, 12), to_time=None), now))
		self.assertTrue(
			home._ended(frappe._dict(scheduled_on=date(2026, 10, 12), to_time=timedelta(hours=9)), now)
		)

	def test_task_title_is_plain_text(self):
		self.assertEqual(home._task_title("<p>Call  <b>Priya</b></p>"), "Call Priya")
		self.assertTrue(home._task_title("x" * 500).endswith("…"))

	def test_first_assignee(self):
		self.assertEqual(candidates._first_assignee('["a@example.com", "b@example.com"]'), "a@example.com")
		self.assertIsNone(candidates._first_assignee(None))
		self.assertIsNone(candidates._first_assignee("not json"))

	def test_job_state_and_days_open(self):
		current = date(2026, 10, 12)
		open_job = frappe._dict(status="Open", publish=1, posted_on=datetime(2026, 10, 2), creation=None)
		closed = frappe._dict(
			status="Closed",
			publish=1,
			posted_on=None,
			creation=datetime(2026, 9, 1),
			closed_on=date(2026, 9, 11),
		)
		self.assertEqual(jobs._state(open_job), "published")
		self.assertEqual(jobs._state(frappe._dict(status="Open", publish=0)), "not_published")
		self.assertEqual(jobs._state(closed), "closed")
		self.assertEqual(jobs._days_open(open_job, current), 10)
		self.assertEqual(jobs._days_open(closed, current), 10)

	def test_filter_conditions(self):
		filters = candidates._filters(
			None, '[["rating", ">=", "4"], ["applied_on", ">", "2026-09-01"], ["source", "=", ""]]'
		)
		self.assertIn(["applicant_rating", ">=", 0.8], filters)
		self.assertIn(["creation", ">", "2026-09-01 23:59:59.999999"], filters)
		# A row without a value is left out.
		self.assertFalse(any(row[0] == "source" for row in filters))

	def test_unknown_filter_is_refused(self):
		for row in (["email_id", "=", "x"], ["rating", "like", "4"], ["rating", ">="]):
			with self.assertRaises(frappe.ValidationError, msg=str(row)):
				candidates._parse_conditions([row])

	def test_applied_between_covers_whole_days(self):
		filters = candidates._filters(None, [["applied_on", "between", "2026-09-01,2026-09-30"]])
		self.assertIn(["creation", "between", ["2026-09-01 00:00:00", "2026-09-30 23:59:59.999999"]], filters)
		for value in ("2026-09-30,2026-09-01", "2026-09-01"):
			with self.assertRaises(frappe.ValidationError, msg=value):
				candidates._filters(None, [["applied_on", "between", value]])

	def test_job_options_are_bounded(self):
		self.assertLessEqual(
			len(candidates.get_job_options(limit=10_000)["jobs"]), candidates.MAX_JOB_OPTIONS
		)
