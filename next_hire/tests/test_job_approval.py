# Run on a test site (nothing is saved: the jobs are built in memory):
#   bench --site <test-site> run-tests --module next_hire.tests.test_job_approval

from contextlib import contextmanager
from datetime import date, datetime
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from next_hire import job_approval
from next_hire.constants import (
	JOB_OPENING,
	JOB_OPENING_APPROVED,
	JOB_OPENING_CLOSED,
	JOB_OPENING_DRAFT,
	JOB_OPENING_OPEN,
)

CREATOR = "creator@example.com"
APPROVER = "approver@example.com"


def _job(old: str, /, **values):
	"""A job as a save would see it: status `old` before the save, `values` changed after."""
	job = frappe.new_doc(JOB_OPENING)
	job.update({"name": "job-approval-test", "job_title": "Approval Test", "owner": CREATOR, "status": old})
	job._doc_before_save = frappe.copy_doc(job)
	job._doc_before_save.name = job.name
	job.update(values)
	job.flags.ignore_permissions = True
	job.is_new = lambda: False
	return job


@contextmanager
def _as(user: str, approver: bool, blockers: list[str] | None = None):
	"""Act as `user`, with job approval on. The staffing plan check finds `blockers`."""
	before = frappe.session.user
	frappe.set_user(user)
	try:
		with (
			patch.object(job_approval, "enabled", return_value=True),
			patch.object(job_approval, "is_approver", return_value=approver),
			patch.object(job_approval, "blockers", return_value=blockers or []),
		):
			yield
	finally:
		frappe.set_user(before)


class TestMoves(IntegrationTestCase):
	def test_a_draft_cannot_open_before_approval(self):
		with _as(APPROVER, True), self.assertRaises(frappe.ValidationError):
			job_approval.validate_job(_job(JOB_OPENING_DRAFT, status=JOB_OPENING_OPEN))

	def test_a_closed_job_reopens_as_draft_only(self):
		with _as(APPROVER, True), self.assertRaises(frappe.ValidationError):
			job_approval.validate_job(_job(JOB_OPENING_CLOSED, status=JOB_OPENING_OPEN))
		job = _job(JOB_OPENING_CLOSED, status=JOB_OPENING_DRAFT, custom_nh_decided_by=APPROVER)
		with _as(CREATOR, False):
			job_approval.validate_job(job)
		self.assertIsNone(job.custom_nh_decided_by)
		self.assertEqual(job.custom_nh_submitted_by, CREATOR)
		self.assertIsNone(job.custom_nh_opened_on)

	def test_only_an_approver_who_did_not_create_the_job_approves_it(self):
		with _as(CREATOR, False), self.assertRaises(frappe.PermissionError):
			job_approval.validate_job(_job(JOB_OPENING_DRAFT, status=JOB_OPENING_APPROVED))
		with _as(CREATOR, True), self.assertRaises(frappe.PermissionError):
			job_approval.validate_job(_job(JOB_OPENING_DRAFT, status=JOB_OPENING_APPROVED))
		job = _job(JOB_OPENING_DRAFT, status=JOB_OPENING_APPROVED)
		with _as(APPROVER, True):
			job_approval.validate_job(job)
		self.assertEqual(job.custom_nh_decided_by, APPROVER)

	def test_who_asked_for_the_approval_cannot_give_it(self):
		job = _job(JOB_OPENING_DRAFT, status=JOB_OPENING_APPROVED, custom_nh_submitted_by=APPROVER)
		with _as(APPROVER, True), self.assertRaises(frappe.PermissionError):
			job_approval.validate_job(job)
		with _as(CREATOR, True):
			job_approval.validate_job(
				_job(JOB_OPENING_DRAFT, status=JOB_OPENING_APPROVED, custom_nh_submitted_by=APPROVER)
			)

	def test_a_job_outside_its_staffing_plan_is_not_approved_or_opened(self):
		for old, new in ((JOB_OPENING_DRAFT, JOB_OPENING_APPROVED), (JOB_OPENING_APPROVED, JOB_OPENING_OPEN)):
			with _as(APPROVER, True, ["Over the plan"]), self.assertRaises(frappe.ValidationError):
				job_approval.validate_job(_job(old, status=new))

	def test_only_an_approver_opens_an_approved_job(self):
		with _as(CREATOR, False), self.assertRaises(frappe.PermissionError):
			job_approval.validate_job(_job(JOB_OPENING_APPROVED, status=JOB_OPENING_OPEN))
		with _as(APPROVER, True):
			job_approval.validate_job(_job(JOB_OPENING_APPROVED, status=JOB_OPENING_OPEN))

	def test_anyone_with_write_closes_a_job(self):
		job = _job(JOB_OPENING_DRAFT, status=JOB_OPENING_CLOSED)
		with _as(CREATOR, False):
			job_approval.validate_job(job)
		self.assertTrue(job.closed_on)

	def test_off_changes_nothing(self):
		with patch.object(job_approval, "enabled", return_value=False):
			job_approval.validate_job(_job(JOB_OPENING_CLOSED, status=JOB_OPENING_OPEN))


class TestGuardedFields(IntegrationTestCase):
	def test_only_an_approver_changes_the_seats_or_pay_of_a_live_job(self):
		with _as(CREATOR, False), self.assertRaises(frappe.PermissionError):
			job_approval.validate_job(_job(JOB_OPENING_OPEN, vacancies=3))

	def test_a_seat_or_pay_change_needs_approval_again(self):
		job = _job(JOB_OPENING_OPEN, vacancies=3, custom_nh_decided_by=CREATOR)
		with _as(APPROVER, True):
			job_approval.validate_job(job)
		self.assertEqual(job.status, JOB_OPENING_DRAFT)
		self.assertEqual(job.custom_nh_submitted_by, APPROVER)
		self.assertIsNone(job.custom_nh_decided_by)
		self.assertTrue(job.flags.job_reapproval)

	def test_other_fields_stay_free(self):
		with _as(CREATOR, False):
			job_approval.validate_job(_job(JOB_OPENING_OPEN, description="<p>New text</p>"))

	def test_hrms_filling_an_empty_plan_is_not_a_change(self):
		self.assertFalse(job_approval._changed("staffing_plan", None, "Plan 2027"))
		self.assertTrue(job_approval._changed("staffing_plan", "Plan 2026", "Plan 2027"))


class TestDecide(IntegrationTestCase):
	def test_send_back_and_reject_need_a_note(self):
		with _as(APPROVER, True):
			for decision in ("send_back", "reject"):
				with self.assertRaises(frappe.ValidationError):
					job_approval.decide(_job(JOB_OPENING_DRAFT), decision, "  ")

	def test_only_a_draft_is_approved(self):
		with _as(APPROVER, True), self.assertRaises(frappe.ValidationError):
			job_approval.decide(_job(JOB_OPENING_OPEN), "approve")


class TestPlanCheck(IntegrationTestCase):
	def row(self, **values):
		return frappe._dict(
			{
				"vacancies": 3,
				"custom_nh_currency": "INR",
				"custom_nh_lower_range": 1_200_000,
				"custom_nh_upper_range": 2_000_000,
				**values,
			}
		)

	def test_a_monthly_band_is_compared_per_year(self):
		job = frappe._dict(currency="INR", lower_range=100_000, upper_range=166_000, salary_per="Month")
		pay = job_approval._pay(job, self.row())
		self.assertEqual(pay["job_upper"], 1_992_000)
		self.assertEqual(pay["over_by"], 0)

	def test_a_band_above_the_plan_shows_by_how_much(self):
		job = frappe._dict(currency="INR", lower_range=1_500_000, upper_range=2_500_000, salary_per="Year")
		self.assertEqual(job_approval._pay(job, self.row())["over_by"], 500_000)

	def test_other_currencies_are_not_compared(self):
		job = frappe._dict(currency="USD", lower_range=50_000, upper_range=90_000, salary_per="Year")
		pay = job_approval._pay(job, self.row())
		self.assertFalse(pay["comparable"])
		self.assertIsNone(pay["over_by"])

	def test_no_band_on_either_side_means_no_pay_check(self):
		job = frappe._dict(currency="INR", lower_range=0, upper_range=0, salary_per="Year")
		self.assertIsNone(job_approval._pay(job, self.row()))
		job.upper_range = 2_000_000
		self.assertIsNone(job_approval._pay(job, self.row(custom_nh_upper_range=0)))


class TestPlanBlockers(IntegrationTestCase):
	def blockers(self, state):
		with patch.object(job_approval, "_plan_state", return_value=state):
			return job_approval.blockers(frappe._dict(designation="Engineer"))

	def test_a_plan_is_required(self):
		self.assertEqual(len(self.blockers({"plan": None})), 1)

	def test_the_plan_must_be_submitted(self):
		self.assertEqual(len(self.blockers({"plan": "Plan", "submitted": False})), 1)

	def test_seats_or_pay_over_the_plan_block(self):
		seats = {"planned": 3, "taken": 2, "needed": 2, "over": 1}
		pay = {"comparable": True, "over_by": 100}
		self.assertEqual(
			len(self.blockers({"plan": "Plan", "submitted": True, "seats": seats, "pay": pay})), 2
		)

	def test_inside_the_plan_or_another_currency_passes(self):
		seats = {"planned": 3, "taken": 0, "needed": 2, "over": 0}
		for pay in (None, {"comparable": False, "over_by": None}, {"comparable": True, "over_by": 0}):
			self.assertEqual(
				self.blockers({"plan": "Plan", "submitted": True, "seats": seats, "pay": pay}), []
			)


class TestSelfApproval(IntegrationTestCase):
	def test_the_requester_approves_their_own_job_when_allowed(self):
		job = _job(JOB_OPENING_DRAFT, status=JOB_OPENING_APPROVED, custom_nh_submitted_by=APPROVER)
		with _as(APPROVER, True), patch.object(job_approval, "self_approval", return_value=True):
			job_approval.validate_job(job)
		self.assertEqual(job.custom_nh_decided_by, APPROVER)

	def test_a_user_without_the_role_still_cannot_approve(self):
		job = _job(JOB_OPENING_DRAFT, status=JOB_OPENING_APPROVED)
		with (
			_as(CREATOR, False),
			patch.object(job_approval, "self_approval", return_value=True),
			self.assertRaises(frappe.PermissionError),
		):
			job_approval.validate_job(job)

	def test_a_self_approval_is_recorded_as_such(self):
		self.assertEqual(job_approval._comment("approve", "", self_approved=True), "Self-approved")
		self.assertEqual(job_approval._comment("approve", "Fine"), "Approved: Fine")

	def test_the_plan_row_needs_a_pay_band(self):
		seats = {"planned": 3, "taken": 0, "needed": 1, "over": 0}
		state = {"plan": "Plan", "submitted": True, "seats": seats, "pay": None, "band": False}
		job = frappe._dict(designation="Engineer")
		with patch.object(job_approval, "_plan_state", return_value=state):
			with patch.object(job_approval, "self_approval", return_value=True):
				self.assertEqual(len(job_approval.blockers(job)), 1)
			with patch.object(job_approval, "self_approval", return_value=False):
				self.assertEqual(job_approval.blockers(job), [])


class TestReminders(IntegrationTestCase):
	def test_working_days_skip_weekends_and_holidays(self):
		friday, tuesday = date(2026, 12, 4), date(2026, 12, 8)
		self.assertEqual(job_approval._working_days(friday, tuesday, set()), 2)
		self.assertEqual(job_approval._working_days(friday, tuesday, {date(2026, 12, 7)}), 1)

	def test_a_review_is_due_until_someone_confirms_it(self):
		with patch.object(job_approval, "get_settings", return_value=frappe._dict(job_review_reminder=1)):
			job = {"status": JOB_OPENING_OPEN, "custom_nh_review_reminded_on": date(2026, 12, 1)}
			self.assertTrue(job_approval.review_due(job))
			self.assertFalse(
				job_approval.review_due({**job, "custom_nh_review_confirmed_on": date(2026, 12, 2)})
			)
			self.assertFalse(job_approval.review_due({**job, "status": JOB_OPENING_CLOSED}))


class TestTimeline(IntegrationTestCase):
	asked = datetime(2026, 12, 7, 10, 0)

	def steps(self, status, changes=(), **values):
		doc = frappe._dict(
			{
				"name": "job-approval-test",
				"owner": CREATOR,
				"creation": datetime(2026, 12, 7, 9, 0),
				"status": status,
				"custom_nh_submitted_by": CREATOR,
				"custom_nh_submitted_on": self.asked,
				"custom_nh_submitted_reason": "Created the job",
				"custom_nh_decided_by": None,
				"custom_nh_decided_on": None,
				"custom_nh_decision_note": None,
				**values,
			}
		)
		with patch.object(job_approval, "_status_changes", return_value=list(changes)):
			result = job_approval.timeline(doc)
		return [(step["key"], step["state"]) for step in result["steps"]], result["next"]

	def test_a_waiting_draft_waits_on_an_approver(self):
		steps, next_step = self.steps(JOB_OPENING_DRAFT)
		self.assertEqual(steps, [("asked", "done"), ("decision", "current"), ("live", "upcoming")])
		self.assertIn("approves", next_step)

	def test_a_sent_back_job_waits_on_who_asked(self):
		steps, _ = self.steps(
			JOB_OPENING_DRAFT,
			custom_nh_decided_by=APPROVER,
			custom_nh_decided_on=datetime(2026, 12, 7, 11, 0),
			custom_nh_decision_note="Lower the pay",
		)
		self.assertEqual(
			steps,
			[("asked", "done"), ("decision", "sent_back"), ("changes", "current"), ("live", "upcoming")],
		)

	def test_a_live_job_shows_approved_and_opened(self):
		opened = {
			"from": JOB_OPENING_APPROVED,
			"to": JOB_OPENING_OPEN,
			"user": APPROVER,
			"at": datetime(2026, 12, 7, 12, 0),
		}
		steps, _ = self.steps(
			JOB_OPENING_OPEN,
			[opened],
			custom_nh_decided_by=APPROVER,
			custom_nh_decided_on=datetime(2026, 12, 7, 11, 0),
		)
		self.assertEqual(steps, [("asked", "done"), ("decision", "done"), ("live", "done")])

	def test_a_job_closed_before_it_opened_was_rejected(self):
		closed = {
			"from": JOB_OPENING_DRAFT,
			"to": JOB_OPENING_CLOSED,
			"user": APPROVER,
			"at": datetime(2026, 12, 7, 11, 0),
		}
		steps, _ = self.steps(
			JOB_OPENING_CLOSED,
			[closed],
			custom_nh_decided_by=APPROVER,
			custom_nh_decided_on=datetime(2026, 12, 7, 11, 0),
		)
		self.assertEqual(steps, [("asked", "done"), ("decision", "rejected")])


class TestSeats(IntegrationTestCase):
	def seats(self, others, hires, vacancies=2, planned=5):
		job = frappe._dict(
			name="job-approval-test", designation="Engineer", staffing_plan="Plan", vacancies=vacancies
		)
		with (
			patch.object(job_approval, "_plan_jobs", return_value=[frappe._dict(row) for row in others]),
			patch.object(job_approval, "_hires", return_value=hires),
		):
			return job_approval._seats(job, "Plan", frappe._dict(vacancies=planned))

	def test_a_filled_and_closed_job_keeps_the_seats_it_used(self):
		seats = self.seats([{"name": "a", "status": JOB_OPENING_CLOSED, "vacancies": 3}], {"a": 2})
		self.assertEqual(seats["taken"], 2)

	def test_a_live_job_takes_its_hires_and_its_open_seats(self):
		seats = self.seats([{"name": "a", "status": JOB_OPENING_OPEN, "vacancies": 3}], {"a": 1})
		self.assertEqual(seats["taken"], 3)
		self.assertEqual(seats["over"], 0)

	def test_drafts_and_rejected_jobs_take_no_seats(self):
		others = [
			{"name": "a", "status": JOB_OPENING_DRAFT, "vacancies": 4},
			{"name": "b", "status": JOB_OPENING_CLOSED, "vacancies": 4},
		]
		self.assertEqual(self.seats(others, {})["taken"], 0)

	def test_over_the_plan(self):
		seats = self.seats([{"name": "a", "status": JOB_OPENING_OPEN, "vacancies": 4}], {}, vacancies=2)
		self.assertEqual(seats["over"], 1)


class TestPlanVersions(IntegrationTestCase):
	def test_jobs_on_every_earlier_version_of_an_amended_plan_take_seats(self):
		amended_from = {"Plan-2": "Plan-1", "Plan-1": "Plan"}
		job = frappe._dict(name="job-approval-test", designation="Engineer", staffing_plan="Plan-2")
		with (
			patch.object(
				frappe.db, "get_value", side_effect=lambda doctype, name, field: amended_from.get(name)
			),
			patch.object(frappe, "get_all", return_value=[]) as get_all,
		):
			job_approval._plan_jobs(job, "Plan-2")
		self.assertEqual(
			get_all.call_args.kwargs["filters"]["staffing_plan"], ["in", ["Plan", "Plan-1", "Plan-2"]]
		)


class TestDefaultStatus(IntegrationTestCase):
	def test_a_job_made_outside_next_hire_starts_open(self):
		# Draft is the first status option; without the default a new job would start as Draft
		# even with job approval off.
		self.assertEqual(frappe.new_doc(JOB_OPENING).status, JOB_OPENING_OPEN)

	def test_with_approval_on_a_new_job_still_starts_as_draft(self):
		job = frappe.new_doc(JOB_OPENING)
		with _as(CREATOR, False):
			job_approval.start_as_draft(job)
		self.assertEqual(job.status, JOB_OPENING_DRAFT)


class TestSeatLimitOverride(IntegrationTestCase):
	def test_hrms_refusal_is_left_out_while_approval_is_on(self):
		from next_hire.overrides.job_opening import JobOpening, NextHireJobOpening

		job = NextHireJobOpening(
			{"doctype": JOB_OPENING, "status": JOB_OPENING_OPEN, "staffing_plan": "Plan"}
		)
		with (
			patch.object(job_approval, "enabled", return_value=True),
			patch.object(JobOpening, "validate_current_vacancies", side_effect=frappe.ValidationError),
		):
			job.validate_current_vacancies()

	def test_hrms_still_links_the_active_plan(self):
		from next_hire.overrides import job_opening

		job = job_opening.NextHireJobOpening(
			{"doctype": JOB_OPENING, "status": JOB_OPENING_DRAFT, "company": "C", "designation": "Engineer"}
		)
		plans = [frappe._dict(name="Plan 2027", vacancies=3)]
		with (
			patch.object(job_approval, "enabled", return_value=True),
			patch.object(job_opening, "get_active_staffing_plan_details", return_value=plans),
		):
			job.validate_current_vacancies()
		self.assertEqual((job.staffing_plan, job.planned_vacancies), ("Plan 2027", 3))

	def test_off_keeps_hrms(self):
		from next_hire.overrides.job_opening import JobOpening, NextHireJobOpening

		job = NextHireJobOpening(
			{"doctype": JOB_OPENING, "status": JOB_OPENING_OPEN, "staffing_plan": "Plan"}
		)
		with (
			patch.object(job_approval, "enabled", return_value=False),
			patch.object(JobOpening, "validate_current_vacancies", side_effect=frappe.ValidationError),
			self.assertRaises(frappe.ValidationError),
		):
			job.validate_current_vacancies()
