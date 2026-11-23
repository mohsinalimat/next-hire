# Run every test in this file (the steps are mocked; nothing is written):
#   bench --site <test-site> run-tests --module next_hire.tests.test_applicant_jobs

from unittest.mock import MagicMock, call, patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import CallbackManager

from next_hire import applicant_jobs
from next_hire.applicant_jobs import RESUME, STAGE_EMAILS


def _step(name: str, calls: list, fail: list | None = None) -> MagicMock:
	"""A step that records its call and raises the errors of `fail`, one per call."""
	fail = list(fail or [])

	def run(**kwargs):
		calls.append(name)
		if fail:
			raise fail.pop(0)

	method = MagicMock(side_effect=run)
	method.__name__ = name
	return method


class TestApplicantJobs(IntegrationTestCase):
	def setUp(self):
		frappe.local.flags.pop(applicant_jobs.PENDING_FLAG, None)
		patches = [
			patch("next_hire.applicant_jobs.frappe.db.commit"),
			patch("next_hire.applicant_jobs.frappe.db.rollback"),
			patch("next_hire.applicant_jobs.frappe.log_error"),
			patch("next_hire.applicant_jobs.time.sleep"),
		]
		for item in patches:
			item.start()
			self.addCleanup(item.stop)

	def run_steps(self, steps: dict, emails, process, ai_skipped=False):
		def process_and_skip(**kwargs):
			process(**kwargs)
			frappe.flags.next_hire_ai_skipped = ai_skipped

		process_and_skip.__name__ = "process_applicant"
		with (
			patch("next_hire.pipeline.send_stage_emails", emails),
			patch("next_hire.resume.process_applicant", process_and_skip),
			patch("next_hire.resume.enqueue_ai") as enqueue_ai,
		):
			applicant_jobs.run_steps("JA-TEST", steps)
		return enqueue_ai

	def test_one_job_per_applicant_with_its_steps(self):
		# CallbackManager has __slots__, so a fresh one stands in for the transaction's.
		after_commit, after_rollback = CallbackManager(), CallbackManager()
		with (
			patch.object(frappe.db, "after_commit", after_commit),
			patch.object(frappe.db, "after_rollback", after_rollback),
		):
			applicant_jobs.queue("JA-TEST", STAGE_EMAILS, stage="Screening")
			applicant_jobs.queue("JA-TEST", RESUME, parse=True)
			applicant_jobs.queue("JA-TEST", RESUME, parse=False)
		self.assertEqual(len(after_commit._functions), 1)
		with patch("next_hire.applicant_jobs.frappe.enqueue") as enqueue:
			after_commit.run()
		enqueue.assert_called_once_with(
			applicant_jobs.run_steps,
			queue="long",
			applicant="JA-TEST",
			steps={STAGE_EMAILS: {"stage": "Screening"}, RESUME: {"parse": True}},
		)

	def test_the_emails_go_before_the_resume_and_ai_last(self):
		calls = []
		emails, process = _step("emails", calls), _step("resume", calls)
		enqueue_ai = self.run_steps(
			{RESUME: {"parse": True}, STAGE_EMAILS: {"stage": "Screening"}}, emails, process, ai_skipped=True
		)
		self.assertEqual(calls, ["emails", "resume"])
		self.assertEqual(
			process.call_args, call(applicant="JA-TEST", new_transaction=True, ask_ai=False, parse=True)
		)
		enqueue_ai.assert_called_once_with("JA-TEST")

	def test_no_ai_job_when_the_answer_is_kept(self):
		calls = []
		enqueue_ai = self.run_steps(
			{RESUME: {"parse": False}}, _step("emails", calls), _step("resume", calls)
		)
		enqueue_ai.assert_not_called()

	def test_a_conflict_runs_only_that_step_again(self):
		calls = []
		conflict = frappe.QueryDeadlockError("1020")
		emails = _step("emails", calls)
		process = _step("resume", calls, fail=[conflict, conflict])
		self.run_steps({STAGE_EMAILS: {"stage": "Screening"}, RESUME: {"parse": True}}, emails, process)
		self.assertEqual(calls, ["emails", "resume", "resume", "resume"])

	def test_a_failed_email_step_still_reads_the_resume(self):
		calls = []
		emails = _step("emails", calls, fail=[ValueError("bad template")])
		self.run_steps(
			{STAGE_EMAILS: {"stage": "Screening"}, RESUME: {"parse": True}}, emails, _step("resume", calls)
		)
		self.assertEqual(calls, ["emails", "resume"])
