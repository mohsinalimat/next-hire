"""Feedback alerts: what happens when an interviewer submits Interview Feedback.

The candidate's owner (their first assignee, else the job's hiring managers) gets an
email: who submitted, their recommendation and how many of the panel are in.
Once the whole panel is in, it asks them to decide the interview (Cleared or Rejected).
The interviewers who have not submitted yet get HR Settings' feedback reminder template,
at most once a day each. Next Hire Settings' Feedback Alerts turns all of it off.

The email links to the candidate in Next Hire. It is a plain email, not an in-app
notification: Next Hire has no notifications yet.
"""

from urllib.parse import quote

import frappe
from frappe import _
from frappe.utils import cint, escape_html, get_url

from next_hire.constants import (
	APP_ROUTE,
	HIRING_MANAGERS_FIELD,
	HR_SETTINGS,
	INTERVIEW,
	INTERVIEW_CANCELLED,
	INTERVIEW_CLEARED,
	INTERVIEW_DETAIL,
	INTERVIEW_FEEDBACK,
	INTERVIEW_REJECTED,
	JOB_APPLICANT,
	JOB_HIRING_MANAGER,
	JOB_OPENING,
	USER,
)
from next_hire.email import send_template
from next_hire.integrations.frappe_appointment import without_default_port
from next_hire.settings import get_settings
from next_hire.utils import first_assignee, interview_rounds, reminded_recently, round_of, submitted_feedback

# An interview with a decision needs no more feedback.
DECIDED = (INTERVIEW_CLEARED, INTERVIEW_REJECTED, INTERVIEW_CANCELLED)


def on_feedback_submit(doc, method=None) -> None:
	"""Send the alerts after the submit commits, in the background. An edited feedback
	(cancelled and amended) sends nothing again."""
	if doc.amended_from or not cint(get_settings().get("feedback_alerts")):
		return
	frappe.enqueue(
		send_feedback_alerts,
		queue="short",
		feedback=doc.name,
		enqueue_after_commit=True,
		now=frappe.flags.in_test,
	)


def send_feedback_alerts(feedback: str) -> None:
	"""Notify the candidate's owner and remind the panel members still to submit.
	Runs as the system: it reads the panel and the owner without the submitter's
	permissions, and sends only to the people on them."""
	doc = frappe.db.get_value(
		INTERVIEW_FEEDBACK,
		feedback,
		["name", "interview", "interviewer", "custom_nh_recommendation", "result", "docstatus"],
		as_dict=True,
	)
	if not doc or doc.docstatus != 1:
		return
	interview = frappe.db.get_value(
		INTERVIEW,
		doc.interview,
		["name", "job_applicant", "job_opening", "interview_type", "status"],
		as_dict=True,
	)
	if not interview or interview.status in DECIDED:
		return

	panel = _panel(interview.name)
	done = {who for name, who in submitted_feedback([interview.name]) if name == interview.name}
	pending = [user for user in panel if user not in done]
	_notify_owners(doc, interview, panel, pending)
	_remind(interview.name, pending)


def _notify_owners(doc, interview, panel: list[str], pending: list[str]) -> None:
	applicant = frappe.db.get_value(
		JOB_APPLICANT, interview.job_applicant, ["name", "applicant_name", "_assign"], as_dict=True
	)
	if not applicant:
		return
	owners = _owners(applicant._assign, interview.job_opening)
	if not owners:
		return
	name = applicant.applicant_name or applicant.name
	round_name = round_of(interview, interview_rounds([interview])) or _("Interview")
	who = frappe.db.get_value(USER, doc.interviewer, "full_name") or doc.interviewer
	verdict = doc.custom_nh_recommendation or doc.result
	if pending:
		subject = _("{0} submitted feedback on {1} ({2}): {3}. {4} of {5} in.").format(
			who, name, round_name, verdict, len(panel) - len(pending), len(panel)
		)
		# Not sent to the submitter: they know.
		submitter = frappe.db.get_value(USER, doc.interviewer, "email")
		owners = [email for email in owners if email != submitter]
	else:
		subject = _("All feedback is in for {0} ({1}). Mark the interview Cleared or Rejected.").format(
			name, round_name
		)
		# Sent to every owner, the last submitter too: the decision is still to make.
	if not owners:
		return
	link = without_default_port(
		get_url(f"{APP_ROUTE}/candidates/{quote(applicant.name, safe='')}?tab=interview")
	)
	frappe.sendmail(
		recipients=owners,
		subject=subject,
		message=f'<p>{escape_html(subject)}</p><p><a href="{escape_html(link)}">{_("Open {0} in Next Hire").format(escape_html(name))}</a></p>',
		reference_doctype=INTERVIEW,
		reference_name=interview.name,
		now=frappe.flags.in_test,
	)


def _owners(assign: str | None, job: str | None) -> list[str]:
	"""The candidate's owner, else the hiring managers of their job: enabled users."""
	owner = first_assignee(assign)
	if owner:
		users = [owner]
	elif job:
		users = frappe.get_all(
			JOB_HIRING_MANAGER,
			filters={"parent": job, "parenttype": JOB_OPENING, "parentfield": HIRING_MANAGERS_FIELD},
			pluck="user",
		)
	else:
		users = []
	if not users:
		return []
	return frappe.get_all(USER, filters={"name": ["in", users], "enabled": 1}, pluck="email")


def _remind(interview: str, pending: list[str]) -> None:
	"""Email HR Settings' feedback reminder to each panel member still to submit, unless
	they got it about this interview in the last 24 hours (also from Remind)."""
	template = frappe.db.get_single_value(HR_SETTINGS, "feedback_reminder_notification_template")
	if not template or not pending:
		return
	emails = frappe.get_all(USER, filters={"name": ["in", pending], "enabled": 1}, pluck="email")
	emails = [
		email for email in emails if email and not reminded_recently(INTERVIEW, interview, email, template)
	]
	if not emails:
		return
	doc = frappe.get_doc(INTERVIEW, interview)
	send_template(template, emails, doc.as_dict(), INTERVIEW, interview, check_permission=False)


def _panel(interview: str) -> list[str]:
	"""The interviewers of the interview, in the order of the panel table."""
	users = frappe.get_all(
		INTERVIEW_DETAIL,
		filters={"parent": interview, "parenttype": INTERVIEW},
		pluck="interviewer",
		order_by="idx asc",
	)
	return list(dict.fromkeys(user for user in users if user))
