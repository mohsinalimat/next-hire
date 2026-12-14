"""Job approval (Next Hire Settings `job_approval`).

A new or reopened job is saved as Draft. A user with the stock HR Manager role (`HR_MANAGER`)
who did not ask for the approval (`custom_nh_submitted_by`: who created, reopened or changed
the job) approves it (Approved), sends it back with a note (it stays Draft) or rejects it with
a note (Closed). An approver then opens it: Open means live and taking candidates. A job is
approved and opened only inside a submitted Staffing Plan (`blockers`). On an Approved or Open
job only an approver changes the seats or the pay (GUARDED_FIELDS), and the change sends the
job back to Draft for another approver. Each decision is stored on the job
(`custom_nh_decided_by`, `_on`, `custom_nh_decision_note`), added to its timeline as a Workflow
comment, and sent as an in-app notification. Two daily reminders, each with its own switch:
approvers about a job waiting for approval, and whether an open job is still needed. With the
setting off, a job opens when it is created, as before.
"""

from datetime import date

import frappe
from frappe import _
from frappe.desk.doctype.notification_log.notification_log import enqueue_create_notification
from frappe.utils import add_days, add_months, cint, flt, get_fullname, get_url, getdate, now_datetime, today

from next_hire.constants import (
	APP_NAME,
	COMMENT,
	HAS_ROLE,
	HR_MANAGER,
	JOB_APPLICANT,
	JOB_APPLICANT_HIRED,
	JOB_OPENING,
	JOB_OPENING_APPROVED,
	JOB_OPENING_CLOSED,
	JOB_OPENING_DRAFT,
	JOB_OPENING_OPEN,
	NOTIFICATION_ALERT,
	STAFFING_PLAN,
	STAFFING_PLAN_DETAIL,
	SYSTEM_USER,
	USER,
	VERSION,
)
from next_hire.integrations.frappe_appointment import without_default_port
from next_hire.notifications import page_path
from next_hire.settings import WEEKEND, get_settings
from next_hire.utils import user_info

ADMINISTRATOR = "Administrator"
WORKFLOW_COMMENT = "Workflow"
SUBMITTED = 1
CANCELLED = 2
# An approved job, live or not yet.
LIVE = (JOB_OPENING_APPROVED, JOB_OPENING_OPEN)
# The fields only an approver may change on an Approved or Open job: its seats and pay.
GUARDED_FIELDS = (
	"vacancies",
	"designation",
	"department",
	"staffing_plan",
	"currency",
	"lower_range",
	"upper_range",
	"salary_per",
)
# Pay periods in a year. A day is a working day; an hour is one of 40 a week.
PERIODS_PER_YEAR = {"Year": 1, "Month": 12, "Week": 52, "Day": 260, "Hour": 2080}
# HRMS's default pay period of a job.
DEFAULT_PERIOD = "Month"
# A decision and the status it sets.
DECISIONS = {"approve": JOB_OPENING_APPROVED, "send_back": JOB_OPENING_DRAFT, "reject": JOB_OPENING_CLOSED}
# Who may move a job from one status to another: "any" (write on the job is enough) or
# "approver". Approve and reject go through `decide`, which also checks who asked.
MOVES = {
	(JOB_OPENING_DRAFT, JOB_OPENING_APPROVED): "approver",
	(JOB_OPENING_DRAFT, JOB_OPENING_CLOSED): "any",
	(JOB_OPENING_APPROVED, JOB_OPENING_OPEN): "approver",
	(JOB_OPENING_APPROVED, JOB_OPENING_DRAFT): "approver",
	(JOB_OPENING_APPROVED, JOB_OPENING_CLOSED): "any",
	(JOB_OPENING_OPEN, JOB_OPENING_DRAFT): "approver",
	(JOB_OPENING_OPEN, JOB_OPENING_CLOSED): "any",
	(JOB_OPENING_CLOSED, JOB_OPENING_DRAFT): "any",
}
# Decisions shown on the job, newest first.
HISTORY_ROWS = 10
# Amendments followed between a cancelled Staffing Plan and the one that replaced it.
MAX_AMENDMENTS = 20


def enabled() -> bool:
	"""Off while tests run, so no app's tests depend on the site's setting; Next Hire's own
	tests turn it on where they need it."""
	if frappe.flags.in_test:
		return False
	return bool(cint(get_settings().job_approval))


def approver_role() -> str:
	"""HR Managers approve jobs and get the reminders."""
	return HR_MANAGER


def is_approver(user: str | None = None) -> bool:
	user = user or frappe.session.user
	return user == ADMINISTRATOR or approver_role() in frappe.get_roles(user)


def asked_by(doc) -> str | None:
	"""Who asked for the job's approval: who created, reopened or changed it."""
	return doc.get("custom_nh_submitted_by") or doc.get("owner")


def self_approval() -> bool:
	"""Whoever asked for a job's approval may give it (Next Hire Settings `job_self_approval`).
	Off while tests run, like `enabled`."""
	if frappe.flags.in_test:
		return False
	return bool(cint(get_settings().job_self_approval))


def can_decide(doc, user: str | None = None) -> bool:
	"""An approver who did not ask for the approval, or any approver with self-approval on.
	Administrator may decide on any job."""
	user = user or frappe.session.user
	return is_approver(user) and (user == ADMINISTRATOR or self_approval() or user != asked_by(doc))


def _skipped() -> bool:
	return bool(frappe.flags.in_install or frappe.flags.in_migrate or frappe.flags.in_patch)


def start_as_draft(doc, method=None) -> None:
	"""Job Opening `before_insert`: a new job waits for approval. A job made Closed stays so."""
	if enabled() and not _skipped() and doc.status != JOB_OPENING_CLOSED:
		doc.status = JOB_OPENING_DRAFT
		_mark_asked(doc, _("Created the job"))


def validate_job(doc, method=None) -> None:
	"""Job Opening `validate`: who may change the status and the guarded fields, the plan an
	approval needs, and the Closed On date of a job closed before it opened."""
	before = None if doc.is_new() else doc.get_doc_before_save()
	old = before.status if before else None
	if doc.status == JOB_OPENING_CLOSED and old not in (JOB_OPENING_OPEN, JOB_OPENING_CLOSED):
		# HRMS sets Closed On only when an Open job closes.
		doc.closed_on = doc.closed_on or today()
	if not before or not enabled() or _skipped():
		return
	if old in LIVE and doc.status in LIVE and (changed := _guarded_changes(doc, before)):
		if not is_approver():
			frappe.throw(
				_("Only users with the {0} role can change {1} on an approved job.").format(
					approver_role(), ", ".join(changed)
				),
				frappe.PermissionError,
			)
		# A change to the seats or pay needs another approver's approval.
		doc.status = JOB_OPENING_DRAFT
		_clear_decision(doc)
		_mark_asked(doc, _("Changed {0}").format(", ".join(changed)))
		doc.flags.job_reapproval = changed
		return
	if old != doc.status:
		_check_move(doc, old, doc.status)
		if old == JOB_OPENING_CLOSED:
			# A reopened job starts a new approval and a new opening.
			_clear_decision(doc)
			_mark_asked(doc, _("Reopened the job"))
			doc.custom_nh_opened_on = None


def _check_move(doc, old: str, new: str) -> None:
	rule = MOVES.get((old, new))
	if rule is None:
		if new == JOB_OPENING_OPEN and old == JOB_OPENING_CLOSED:
			frappe.throw(_("A reopened job goes back to Draft and needs approval before it opens."))
		if new == JOB_OPENING_OPEN:
			frappe.throw(_("Approve the job before it opens."))
		frappe.throw(_("A job cannot move from {0} to {1}.").format(_(old), _(new)))
	if rule == "approver" and not is_approver():
		frappe.throw(
			_("Only users with the {0} role can do this on a job awaiting or after approval.").format(
				approver_role()
			),
			frappe.PermissionError,
		)
	if new == JOB_OPENING_APPROVED and not can_decide(doc):
		frappe.throw(
			_("You asked for this approval, so another approver must approve it."), frappe.PermissionError
		)
	if new in LIVE:
		_check_plan(doc)
	if new == JOB_OPENING_APPROVED and not doc.flags.job_decision:
		# Approved outside `decide` (Desk): still record who and when.
		_record(doc, "")


def _guarded_changes(doc, before) -> list[str]:
	meta = frappe.get_meta(JOB_OPENING)
	return [
		_(meta.get_label(field))
		for field in GUARDED_FIELDS
		if meta.has_field(field) and _changed(field, before.get(field), doc.get(field))
	]


def _changed(field: str, old, new) -> bool:
	# HRMS fills an empty Staffing Plan from the company and designation on save.
	if field == "staffing_plan" and not old:
		return False
	if field in ("vacancies", "lower_range", "upper_range"):
		return flt(old) != flt(new)
	return (old or "") != (new or "")


def decide(doc, decision: str, note: str | None = None) -> None:
	"""Approve, send back or reject a job. Send back and reject need a note."""
	if decision not in DECISIONS:
		frappe.throw(_("Unknown decision: {0}").format(decision))
	if not enabled():
		frappe.throw(_("Job approval is off in Next Hire Settings."))
	note = (note or "").strip()
	if decision != "approve" and not note:
		frappe.throw(_("Add a note to send back or reject a job."))
	allowed = (JOB_OPENING_DRAFT, JOB_OPENING_APPROVED) if decision == "send_back" else (JOB_OPENING_DRAFT,)
	if doc.status not in allowed:
		frappe.throw(_("A job that is {0} cannot be decided on.").format(_(doc.status)))
	if not can_decide(doc):
		if is_approver():
			frappe.throw(
				_("You asked for this approval, so another approver must decide on it."),
				frappe.PermissionError,
			)
		frappe.throw(
			_("Only users with the {0} role can approve, send back or reject a job.").format(approver_role()),
			frappe.PermissionError,
		)
	self_approved = decision == "approve" and frappe.session.user == asked_by(doc)
	doc.status = DECISIONS[decision]
	_record(doc, note)
	doc.flags.job_decision = decision
	doc.save()
	doc.add_comment(WORKFLOW_COMMENT, _comment(decision, note, self_approved))
	_notify(
		[asked_by(doc)],
		doc,
		{
			"approve": _("{sender} approved the job {job}"),
			"send_back": _("{sender} sent back the job {job}"),
			"reject": _("{sender} rejected the job {job}"),
		}[decision],
		note,
	)


def ask_again(doc) -> None:
	"""After a send back: clear the decision and ask the approvers again."""
	if not enabled():
		frappe.throw(_("Job approval is off in Next Hire Settings."))
	if doc.status != JOB_OPENING_DRAFT or not doc.custom_nh_decided_on:
		frappe.throw(_("Only a job that was sent back can be sent for approval again."))
	_clear_decision(doc)
	_mark_asked(doc, _("Made the changes and sent it again"))
	doc.save()
	doc.add_comment(WORKFLOW_COMMENT, _("Asked for approval again"))
	_notify_approvers(doc)


def confirm_still_needed(doc) -> None:
	"""An approver confirms that an open job is still needed: the next reminder counts from today."""
	if not is_approver():
		frappe.throw(
			_("Only users with the {0} role can confirm that a job is still needed.").format(approver_role()),
			frappe.PermissionError,
		)
	if doc.status != JOB_OPENING_OPEN:
		frappe.throw(_("Only an open job can be confirmed as still needed."))
	frappe.db.set_value(JOB_OPENING, doc.name, "custom_nh_review_confirmed_on", today())
	doc.add_comment(WORKFLOW_COMMENT, _("Confirmed still needed"))


def _mark_asked(doc, reason: str) -> None:
	"""A new approval round: who asked, when and why."""
	doc.custom_nh_submitted_by = frappe.session.user
	doc.custom_nh_submitted_on = now_datetime()
	doc.custom_nh_submitted_reason = reason


def _clear_decision(doc) -> None:
	doc.custom_nh_decided_by = None
	doc.custom_nh_decided_on = None
	doc.custom_nh_decision_note = None


def _record(doc, note: str) -> None:
	doc.custom_nh_decided_by = frappe.session.user
	doc.custom_nh_decided_on = now_datetime()
	doc.custom_nh_decision_note = note or None


def _comment(decision: str, note: str, self_approved: bool = False) -> str:
	label = {"approve": _("Approved"), "send_back": _("Sent back"), "reject": _("Rejected")}[decision]
	if self_approved:
		label = _("Self-approved")
	return f"{label}: {note}" if note else label


def notify_on_update(doc, method=None) -> None:
	"""Job Opening `on_update`: a job that starts waiting (new, reopened, or its seats or pay
	changed) is announced to the approvers. Decisions notify the asker in `decide`."""
	if not enabled() or _skipped() or doc.status != JOB_OPENING_DRAFT or doc.flags.job_decision:
		return
	if changed := doc.flags.job_reapproval:
		doc.add_comment(WORKFLOW_COMMENT, _("Sent back for approval: {0} changed").format(", ".join(changed)))
		_notify_approvers(
			doc, _("{sender} changed the seats or pay of the job {job}. It needs your approval again")
		)
		return
	before = doc.get_doc_before_save()
	if before is None or before.status == JOB_OPENING_CLOSED:
		_notify_approvers(doc)


def _notify_approvers(doc, subject: str | None = None) -> None:
	_notify(approver_emails(), doc, subject or _("{sender} asks you to approve the job {job}"))


def approver_emails() -> list[str]:
	"""Enabled desk users with the HR Manager role."""
	user, has_role = frappe.qb.DocType(USER), frappe.qb.DocType(HAS_ROLE)
	rows = (
		frappe.qb.from_(user)
		.join(has_role)
		.on((has_role.parent == user.name) & (has_role.parenttype == USER))
		.select(user.email)
		.distinct()
		.where(
			(has_role.role == approver_role())
			& (user.enabled == 1)
			& (user.user_type == SYSTEM_USER)
			& (user.name != ADMINISTRATOR)
		)
		.run(pluck=True)
	)
	return [email for email in rows if email]


def _notify(
	users: list[str], doc, subject: str, note: str | None = None, sender: str | None = None, **values
) -> None:
	"""In-app notification on the job. `subject` names {sender} and {job}, and any `values`."""
	sender = sender or frappe.session.user
	users = [user for user in users if user and user != sender]
	if not users:
		return
	enqueue_create_notification(
		users,
		{
			"type": NOTIFICATION_ALERT,
			"app": APP_NAME,
			"link": without_default_port(get_url(page_path(JOB_OPENING, doc.name))),
			"document_type": JOB_OPENING,
			"document_name": doc.name,
			"subject": subject.format(
				sender=frappe.bold(get_fullname(sender)), job=frappe.bold(doc.job_title), **values
			),
			"email_content": note or "",
			"from_user": sender,
		},
	)


# Reminders: scheduled every day, each sends nothing while its switch is off.


def send_approval_reminders() -> None:
	"""Approvers hear about each job still waiting for approval (not sent back) once it has
	waited `job_approval_reminder_days` working days, and again every working day after."""
	settings = get_settings()
	if not enabled() or not cint(settings.job_approval_reminder):
		return
	after = max(cint(settings.job_approval_reminder_days), 1)
	current = getdate(today())
	approvers = approver_emails()
	for job in frappe.get_all(
		JOB_OPENING,
		filters={"status": JOB_OPENING_DRAFT, "custom_nh_decided_on": ["is", "not set"]},
		fields=["name", "job_title", "company", "owner", "custom_nh_submitted_on"],
	):
		holidays = _holidays(job.company)
		if not _is_working_day(current, holidays):
			continue
		since = getdate(job.custom_nh_submitted_on or frappe.db.get_value(JOB_OPENING, job.name, "creation"))
		waited = _working_days(since, current, holidays)
		if waited >= after:
			_notify(
				approvers,
				job,
				_("The job {job} still needs your approval"),
				sender=ADMINISTRATOR,
			)


def send_review_reminders() -> None:
	"""Approvers are asked whether each open job is still needed every `job_review_months`
	months, counted from its opening, the last reminder or the last confirmation. The job
	stays open whatever the answer: only a person closes it."""
	settings = get_settings()
	if not cint(settings.job_review_reminder):
		return
	months = max(cint(settings.job_review_months), 1)
	current = getdate(today())
	approvers = approver_emails()
	for job in frappe.get_all(
		JOB_OPENING,
		filters={"status": JOB_OPENING_OPEN},
		fields=[
			"name",
			"job_title",
			"posted_on",
			"creation",
			"custom_nh_opened_on",
			"custom_nh_review_reminded_on",
			"custom_nh_review_confirmed_on",
		],
	):
		since = max(
			getdate(day)
			for day in (
				job.custom_nh_opened_on or job.posted_on or job.creation,
				job.custom_nh_review_reminded_on,
				job.custom_nh_review_confirmed_on,
			)
			if day
		)
		if current < getdate(add_months(since, months)):
			continue
		frappe.db.set_value(
			JOB_OPENING, job.name, "custom_nh_review_reminded_on", current, update_modified=False
		)
		_notify(
			approvers,
			job,
			_("Please confirm whether the job {job} is still needed"),
			sender=ADMINISTRATOR,
		)


def review_due(job) -> bool:
	"""The job was asked about and nobody has confirmed it since."""
	reminded = job.get("custom_nh_review_reminded_on")
	confirmed = job.get("custom_nh_review_confirmed_on")
	return bool(
		cint(get_settings().job_review_reminder)
		and job.get("status") == JOB_OPENING_OPEN
		and reminded
		and (not confirmed or getdate(confirmed) < getdate(reminded))
	)


def _holidays(company: str | None) -> set[date]:
	"""The dates of the company's default Holiday List (ERPNext), weekly offs included."""
	holiday_list = company and frappe.db.get_value("Company", company, "default_holiday_list")
	if not holiday_list:
		return set()
	return {
		getdate(day)
		for day in frappe.get_all(
			"Holiday", filters={"parent": holiday_list, "parenttype": "Holiday List"}, pluck="holiday_date"
		)
	}


def _is_working_day(day: date, holidays: set[date]) -> bool:
	return day.weekday() not in WEEKEND and day not in holidays


def _working_days(since: date, until: date, holidays: set[date]) -> int:
	"""Working days after `since`, up to and including `until`."""
	days, day = 0, add_days(since, 1)
	while getdate(day) <= until:
		days += _is_working_day(getdate(day), holidays)
		day = add_days(day, 1)
	return days


# The Staffing Plan an approval needs.


def blockers(job) -> list[str]:
	"""Why the job cannot be approved or opened: it needs a submitted Staffing Plan with a
	row for its designation, and must fit that row's seats and yearly pay band. A pay band
	missing on either side, or in another currency, is not checked, except that with
	self-approval on the plan row must have one: the plan is then the only check on pay."""
	state = _plan_state(job)
	if not state["plan"]:
		return [
			_("Link a submitted staffing plan with a row for the designation {0}.").format(
				job.designation or ""
			)
		]
	reasons = []
	if not state["submitted"]:
		return [_("Submit the staffing plan {0} first.").format(state["plan"])]
	if state["seats"]["over"]:
		over = state["seats"]["over"]
		message = (
			_("Over the staffing plan by 1 seat") if over == 1 else _("Over the staffing plan by {0} seats")
		)
		reasons.append(
			_("{0}. Ask an {1} to amend the plan, or reduce the vacancies.").format(
				message.format(over), _(approver_role())
			)
		)
	if self_approval() and not state["band"]:
		reasons.append(
			_("Add a pay band to the {0} row of the staffing plan {1}.").format(
				job.designation, state["plan"]
			)
		)
	pay = state["pay"]
	if pay and pay["comparable"] and pay["over_by"]:
		reasons.append(
			_(
				"The pay is above the staffing plan's pay band. Ask an {0} to amend the plan, or lower the pay."
			).format(_(approver_role()))
		)
	return reasons


def _check_plan(doc) -> None:
	if reasons := blockers(doc):
		frappe.throw(" ".join(reasons), title=_("Not inside the staffing plan"))


def current_plan(name: str | None) -> str | None:
	"""The plan itself, or for a cancelled plan the amendment that replaced it."""
	for _step in range(MAX_AMENDMENTS):
		if not name or frappe.db.get_value(STAFFING_PLAN, name, "docstatus") != CANCELLED:
			return name
		name = frappe.db.get_value(STAFFING_PLAN, {"amended_from": name}, "name")
	return name


def _plan_versions(plan: str) -> list[str]:
	"""The plan and the cancelled versions it was amended from, newest first."""
	versions = [plan]
	for _step in range(MAX_AMENDMENTS):
		previous = frappe.db.get_value(STAFFING_PLAN, versions[-1], "amended_from")
		if not previous or previous in versions:
			break
		versions.append(previous)
	return versions


def _plan_state(job) -> dict:
	"""The job's current plan (amendments followed), whether it is submitted, and the seats
	and pay of its row for the job's designation. `plan` None without a plan or a row."""
	plan = current_plan(job.get("staffing_plan"))
	row = None
	if plan and job.get("designation"):
		row = frappe.db.get_value(
			STAFFING_PLAN_DETAIL,
			{"parent": plan, "designation": job.designation},
			["vacancies", "custom_nh_currency", "custom_nh_lower_range", "custom_nh_upper_range"],
			as_dict=True,
		)
	if not row:
		return {"plan": None}
	return {
		"plan": plan,
		"submitted": frappe.db.get_value(STAFFING_PLAN, plan, "docstatus") == SUBMITTED,
		"seats": _seats(job, plan, row),
		"pay": _pay(job, row),
		"band": bool(flt(row.custom_nh_upper_range)),
	}


def approval_info(job) -> dict | None:
	"""What the Job page shows about the approval and the still-needed reminder, or None
	when neither is on."""
	review = bool(cint(get_settings().job_review_reminder))
	if not enabled() and not review:
		return None
	values = frappe.db.get_value(
		JOB_OPENING,
		job.name,
		[
			"owner",
			"custom_nh_submitted_by",
			"custom_nh_submitted_on",
			"custom_nh_review_reminded_on",
			"custom_nh_review_confirmed_on",
		],
		as_dict=True,
	)
	history = frappe.get_all(
		COMMENT,
		filters={
			"reference_doctype": JOB_OPENING,
			"reference_name": job.name,
			"comment_type": WORKFLOW_COMMENT,
		},
		fields=["content", "owner", "creation"],
		order_by="creation desc",
		limit=HISTORY_ROWS,
	)
	asker = asked_by(values)
	people = user_info([job.custom_nh_decided_by, asker, *(row.owner for row in history)])
	can_read_plan = frappe.has_permission(STAFFING_PLAN, "read")
	return {
		"enabled": enabled(),
		"role": approver_role(),
		"is_approver": is_approver(),
		"can_decide": can_decide(values),
		"is_creator": asker == frappe.session.user,
		"self_approval": self_approval(),
		"self_approved": bool(job.custom_nh_decided_by) and job.custom_nh_decided_by == asker,
		"asked_by": people.get(asker),
		"asked_on": values.custom_nh_submitted_on,
		"decided_by": people.get(job.custom_nh_decided_by),
		"decided_on": job.custom_nh_decided_on,
		"note": job.custom_nh_decision_note,
		"plan_check": _plan_state(job) if can_read_plan else None,
		# Shown to everyone: they say why Approve or Open is not offered.
		"blockers": blockers(job) if enabled() else [],
		"review_due": review_due({**values, "status": job.status}),
		"history": [{**row, "person": people.get(row.owner)} for row in history],
		"edits": frappe.db.count(VERSION, {"ref_doctype": JOB_OPENING, "docname": job.name}),
	}


def _seats(job, plan: str, row) -> dict:
	"""Seats of the plan row for the designation: planned, used by the plan's other jobs, and
	needed by this one. Each other job uses its hires, plus the seats it still has open while
	Approved or Open (a job without vacancies needs one). Counted live, so a job that filled
	and closed keeps the seats it used."""
	others = _plan_jobs(job, plan)
	hires = _hires([other.name for other in others])
	taken = 0
	for other in others:
		hired = hires.get(other.name, 0)
		taken += hired
		if other.status in LIVE:
			taken += max((cint(other.vacancies) or 1) - hired, 0)
	planned, needed = cint(row.vacancies), cint(job.vacancies) or 1
	return {"planned": planned, "taken": taken, "needed": needed, "over": max(taken + needed - planned, 0)}


def _plan_jobs(job, plan: str) -> list:
	"""The other jobs of the plan for the job's designation, including those linked to any
	version the plan was amended from: their seats count against the amended plan."""
	plans = {*_plan_versions(plan), job.get("staffing_plan")} - {None}
	return frappe.get_all(
		JOB_OPENING,
		filters={
			"staffing_plan": ["in", sorted(plans)],
			"designation": job.designation,
			"name": ["!=", job.name],
		},
		fields=["name", "status", "vacancies"],
	)


def _hires(jobs: list[str]) -> dict[str, int]:
	"""Hired candidates (Job Applicant status Accepted) per job."""
	if not jobs:
		return {}
	return {
		row.job_title: cint(row.count)
		for row in frappe.get_all(
			JOB_APPLICANT,
			filters={"job_title": ["in", jobs], "status": JOB_APPLICANT_HIRED},
			fields=["job_title", {"COUNT": "*", "as": "count"}],
			group_by="job_title",
			order_by=None,
		)
	}


def _pay(job, row) -> dict | None:
	"""The job's pay band per year against the plan's yearly band. None when either has no
	upper range; `comparable` is False when the currencies differ."""
	upper = flt(row.custom_nh_upper_range)
	if not upper or not flt(job.upper_range):
		return None
	per_year = PERIODS_PER_YEAR.get(job.salary_per or DEFAULT_PERIOD, PERIODS_PER_YEAR[DEFAULT_PERIOD])
	job_upper = flt(job.upper_range) * per_year
	same_currency = not (row.custom_nh_currency and job.currency) or row.custom_nh_currency == job.currency
	return {
		"currency": row.custom_nh_currency or job.currency,
		"job_lower": flt(job.lower_range) * per_year or None,
		"job_upper": job_upper,
		"plan_lower": flt(row.custom_nh_lower_range) or None,
		"plan_upper": upper,
		"comparable": same_currency,
		"over_by": max(job_upper - upper, 0) if same_currency else None,
	}


# The Job page's Timeline: the current approval round as steps.

# A step's state: done, the one waiting now, still to come, sent back, or rejected.
DONE, CURRENT, UPCOMING, SENT_BACK, REJECTED = "done", "current", "upcoming", "sent_back", "rejected"
# Status changes read for the opened and closed steps.
MAX_STATUS_SAVES = 200


def timeline(doc) -> dict:
	"""The job's latest approval round as steps (sent for approval, the decision, live,
	closed), each with who, when and a note, and who acts next. Earlier rounds are not
	shown: the steps stay the same and show where the job is now. A job that never went
	through approval shows created, opened and closed."""
	changes = _status_changes(doc.name)
	asked_on = doc.get("custom_nh_submitted_on")
	if not asked_on:
		steps, next_step = _steps_without_approval(doc, changes), None
	else:
		steps, next_step = _approval_steps(doc, changes, asked_on)
	people = user_info(step.get("user") for step in steps)
	for step in steps:
		step["person"] = people.get(step.get("user"))
		step["at"] = str(step["at"]) if step.get("at") else None
	return {"steps": steps, "next": next_step}


def _approval_steps(doc, changes: list[dict], asked_on) -> tuple[list[dict], str]:
	asker = asked_by(doc)
	asker_name = get_fullname(asker) if asker else _("the person who asked")
	since = [change for change in changes if change["at"] >= asked_on]
	opened = next((c for c in reversed(since) if c["to"] == JOB_OPENING_OPEN), None)
	closed = next((c for c in reversed(since) if c["to"] == JOB_OPENING_CLOSED), None)
	decided = doc.custom_nh_decided_on and doc.custom_nh_decided_on >= asked_on
	decision = {
		"user": doc.custom_nh_decided_by,
		"at": doc.custom_nh_decided_on,
		"note": doc.custom_nh_decision_note,
	}
	steps = [
		{
			"key": "asked",
			"title": _("Sent for approval"),
			"state": DONE,
			"user": asker,
			"at": asked_on,
			"note": doc.get("custom_nh_submitted_reason"),
		}
	]
	live = {"key": "live", "title": _("Live"), "state": UPCOMING}
	if doc.status == JOB_OPENING_DRAFT and decided:
		steps += [
			{"key": "decision", "title": _("Sent back"), "state": SENT_BACK, **decision},
			{
				"key": "changes",
				"title": _("Changes"),
				"state": CURRENT,
				"note": _("Waiting for {0} to make the changes and send it again").format(asker_name),
			},
			live,
		]
		return steps, _("{0} makes the changes and sends it again").format(asker_name)
	if doc.status == JOB_OPENING_DRAFT:
		steps += [
			{
				"key": "decision",
				"title": _("Approval"),
				"state": CURRENT,
				"note": _("Waiting for an {0} to approve, send back or reject it").format(_(approver_role())),
			},
			live,
		]
		return steps, _("An {0} approves, sends back or rejects it").format(_(approver_role()))
	if doc.status == JOB_OPENING_CLOSED and not opened:
		steps.append({"key": "decision", "title": _("Rejected"), "state": REJECTED, **decision})
		return steps, _("Rejected. Reopen it to ask for approval again")
	approved = _("Self-approved") if decided and doc.custom_nh_decided_by == asker else _("Approved")
	steps.append({"key": "decision", "title": approved, "state": DONE, **(decision if decided else {})})
	if doc.status == JOB_OPENING_APPROVED:
		live.update(state=CURRENT, note=_("Waiting for an {0} to open it").format(_(approver_role())))
		return [*steps, live], _("An {0} opens it").format(_(approver_role()))
	live.update(state=DONE, title=_("Opened"), user=opened and opened["user"], at=opened and opened["at"])
	steps.append(live)
	if doc.status == JOB_OPENING_CLOSED:
		steps.append(
			{
				"key": "closed",
				"title": _("Closed"),
				"state": DONE,
				"user": closed and closed["user"],
				"at": closed and closed["at"],
			}
		)
		return steps, _("Closed. Reopen it to ask for approval again")
	return steps, _("Live and taking candidates")


def _steps_without_approval(doc, changes: list[dict]) -> list[dict]:
	"""A job that never went through approval: created, then its latest opening and closing."""
	steps = [{"key": "created", "title": _("Created"), "state": DONE, "user": doc.owner, "at": doc.creation}]
	opened = next((c for c in reversed(changes) if c["to"] == JOB_OPENING_OPEN), None)
	if doc.status in (JOB_OPENING_OPEN, JOB_OPENING_CLOSED):
		steps.append(
			{
				"key": "live",
				"title": _("Opened"),
				"state": DONE,
				"user": opened["user"] if opened else doc.owner,
				"at": opened["at"] if opened else doc.creation,
			}
		)
	if doc.status == JOB_OPENING_CLOSED:
		closed = next((c for c in reversed(changes) if c["to"] == JOB_OPENING_CLOSED), None)
		steps.append(
			{
				"key": "closed",
				"title": _("Closed"),
				"state": DONE,
				"user": closed and closed["user"],
				"at": closed and closed["at"],
			}
		)
	return steps


def _status_changes(name: str) -> list[dict]:
	"""The job's status changes, oldest first, from its Version rows (Track Changes)."""
	changes = []
	for save in frappe.get_all(
		VERSION,
		filters={"ref_doctype": JOB_OPENING, "docname": name, "data": ["like", '%"status"%']},
		fields=["data", "owner", "creation"],
		order_by="creation desc",
		limit=MAX_STATUS_SAVES,
	):
		for field, old, new in (frappe.parse_json(save.data) or {}).get("changed") or []:
			if field == "status":
				changes.append({"from": old, "to": new, "user": save.owner, "at": save.creation})
	return list(reversed(changes))
