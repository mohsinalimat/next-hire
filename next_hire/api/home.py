"""Home endpoints, one per card, so each card loads on its own.

Each endpoint checks read permission on the doctypes its card shows, and reads through
`frappe.get_list`, so the user's role permissions, user permissions and permission
query conditions apply. The jobs card uses `next_hire.api.jobs.get_jobs`.
"""

from collections import defaultdict
from datetime import date, datetime, time, timedelta

import frappe
from frappe import _
from frappe.utils import cint, get_datetime, getdate, now_datetime, strip_html, today

from next_hire.constants import (
	COMMUNICATION,
	EMPLOYEE,
	EVENT,
	EVENT_ATTENDING,
	EVENT_PARTICIPANTS,
	HIRING_DOCTYPES,
	HR_SETTINGS,
	INTERVIEW,
	INTERVIEW_CANCELLED,
	INTERVIEW_FEEDBACK,
	INTERVIEW_UNDECIDED,
	JOB_APPLICANT,
	JOB_APPLICANT_OPEN,
	JOB_OFFER,
	JOB_OFFER_ACCEPTED,
	JOB_OFFER_AWAITING,
	JOB_OFFER_REJECTED,
	JOB_OPENING,
	JOB_OPENING_OPEN,
	LEAVE_APPLICATION,
	LEAVE_APPROVED,
	TODO,
	TODO_OPEN,
	USER,
)
from next_hire.email import send_template
from next_hire.settings import fresh_since, get_settings
from next_hire.utils import (
	COUNT,
	NOT_CANCELLED,
	SUBMITTED,
	Period,
	check_read,
	count,
	count_by,
	interview_panels,
	page_size,
	submitted_feedback,
	user_info,
)

INTERVIEW_RANGES = ("today", "week", "past", "day")
MAX_INTERVIEW_ROWS = 20
# Evaluations and pending feedback look at interviews held in the last this many days.
REVIEW_WINDOW_DAYS = 30
# Interviews read for those two cards. Far more than a team holds in the window.
MAX_REVIEW_INTERVIEWS = 500
MAX_EVALUATION_ROWS = 30
OFFER_HISTORY_DAYS = 90
FEEDBACK_HISTORY_DAYS = 90
MAX_OUT_OF_OFFICE_PEOPLE = 5
TASK_TITLE_LENGTH = 140


@frappe.whitelist(methods=["GET"])
def get_summary() -> dict:
	"""The greeting line and the KPI tiles. A number is None when the user cannot read its doctype."""
	current = getdate(today())
	last_7_days = Period(current - timedelta(days=6), current)
	last_30_days = Period(current - timedelta(days=29), current)
	week = _calendar_week(current)
	summary = dict.fromkeys(
		(
			"open_jobs",
			"new_applicants",
			"applicants_since_yesterday",
			"interviews_today",
			"interviews_this_week",
			"offers_out",
			"hires",
			"overdue_tasks",
		)
	)

	if _can_read(JOB_APPLICANT):
		summary["new_applicants"] = _metric(
			_count_applicants(last_7_days), _count_applicants(last_7_days.previous)
		)
		since = current - timedelta(days=1)
		summary["applicants_since_yesterday"] = count(
			JOB_APPLICANT, [["creation", ">=", f"{since} 00:00:00"]]
		)

	if _can_read(JOB_OPENING):
		totals = frappe.get_list(
			JOB_OPENING,
			fields=[COUNT, {"SUM": "vacancies", "as": "openings"}],
			filters=[["status", "=", JOB_OPENING_OPEN]],
			order_by=None,
		)[0]
		summary["open_jobs"] = {"jobs": cint(totals.count), "openings": cint(totals.openings)}

	if _can_read(INTERVIEW):
		summary["interviews_today"] = _count_interviews(Period(current, current))
		summary["interviews_this_week"] = _metric(_count_interviews(week), _count_interviews(week.previous))

	if _can_read(JOB_OFFER):
		awaiting = [["status", "=", JOB_OFFER_AWAITING], SUBMITTED]
		summary["offers_out"] = {
			"value": count(JOB_OFFER, awaiting),
			"sent": count(JOB_OFFER, [*awaiting, last_7_days.date_filter("offer_date")]),
		}

	if _can_read(EMPLOYEE):
		summary["hires"] = _metric(_count_hires(last_30_days), _count_hires(last_30_days.previous))

	if _can_read(TODO):
		summary["overdue_tasks"] = count(TODO, [*_my_open_tasks(), ["date", "<", current]], HIRING_TASK)

	return summary


@frappe.whitelist(methods=["GET"])
def get_interviews(when: str = "today", day: str | None = None) -> dict:
	"""Interviews today, this week (Monday to Sunday), in the past, or on one day
	(`when="day"` with `day`), with their panel."""
	check_read(INTERVIEW)
	if when not in INTERVIEW_RANGES:
		frappe.throw(_("Unknown interview range: {0}").format(when))

	current = getdate(today())
	filters = [["status", "!=", INTERVIEW_CANCELLED], NOT_CANCELLED]
	order_by = "scheduled_on asc, from_time asc"
	if when == "today":
		filters.append(["scheduled_on", "=", current])
	elif when == "day":
		if not day:
			frappe.throw(_("Pick a day"))
		filters.append(["scheduled_on", "=", getdate(day)])
	elif when == "week":
		filters.append(_calendar_week(current).date_filter("scheduled_on"))
	else:
		filters.append(["scheduled_on", "<", current])
		order_by = "scheduled_on desc, from_time desc"

	interviews = frappe.get_list(
		INTERVIEW,
		fields=[*_INTERVIEW_FIELDS, "status", "from_time", "to_time"],
		filters=filters,
		order_by=order_by,
		limit=MAX_INTERVIEW_ROWS,
	)
	panels = interview_panels([row.name for row in interviews])
	people = user_info(user for users in panels.values() for user in users)
	accepted = _accepted_invites([row.name for row in interviews])
	return {
		"rows": [
			{
				**_interview_row(row),
				"status": row.status,
				"from_time": _time(row.from_time),
				"to_time": _time(row.to_time),
				"interviewers": [
					{**people[user], "accepted": (row.name, user) in accepted}
					for user in panels.get(row.name, [])
					if user in people
				],
			}
			for row in interviews
		]
	}


@frappe.whitelist(methods=["GET"])
def get_interview_days(from_date: str, to_date: str) -> dict:
	"""Interviews per day in a range, for the dots on the month calendar."""
	check_read(INTERVIEW)
	period = Period.from_args(from_date, to_date)
	rows = frappe.get_list(
		INTERVIEW,
		fields=["scheduled_on", COUNT],
		filters=[
			period.date_filter("scheduled_on"),
			["status", "!=", INTERVIEW_CANCELLED],
			NOT_CANCELLED,
		],
		group_by="scheduled_on",
		order_by=None,
	)
	return {"days": {str(row.scheduled_on): cint(row.count) for row in rows if row.scheduled_on}}


@frappe.whitelist(methods=["GET"])
def get_out_of_office() -> dict:
	"""Interviewers of today's interviews who are on approved leave today."""
	check_read(LEAVE_APPLICATION, INTERVIEW)
	current = getdate(today())
	interviews = frappe.get_list(
		INTERVIEW,
		filters=[["scheduled_on", "=", current], ["status", "!=", INTERVIEW_CANCELLED], NOT_CANCELLED],
		pluck="name",
		order_by=None,
	)
	interviewers = {user for users in interview_panels(interviews).values() for user in users}
	# Employee is read without its permissions: only the link from user to employee is
	# used, to find the leave below, which is read with the user's permissions.
	employees = (
		frappe.get_all(EMPLOYEE, filters={"user_id": ["in", list(interviewers)]}, pluck="name")
		if interviewers
		else []
	)
	if not employees:
		return {"total": 0, "people": []}
	leaves = frappe.get_list(
		LEAVE_APPLICATION,
		fields=["employee", "employee_name"],
		filters=[
			["employee", "in", employees],
			["status", "=", LEAVE_APPROVED],
			["from_date", "<=", current],
			["to_date", ">=", current],
			SUBMITTED,
		],
		order_by="employee_name asc",
	)
	people = {leave.employee: leave.employee_name for leave in leaves}
	return {
		"total": len(people),
		"people": [
			{"employee": employee, "name": name}
			for employee, name in list(people.items())[:MAX_OUT_OF_OFFICE_PEOPLE]
		],
	}


@frappe.whitelist(methods=["GET"])
def get_applicants_to_review(limit: int = 4) -> dict:
	"""The newest Open applications, and how many of them are new (the New window of
	Next Hire Settings)."""
	check_read(JOB_APPLICANT)
	open_status = ["status", "=", JOB_APPLICANT_OPEN]
	since = fresh_since()
	rows = frappe.get_list(
		JOB_APPLICANT,
		fields=[
			"name",
			"applicant_name",
			"job_title",
			"job_title.job_title as job_name",
			"source",
			"applicant_rating",
			"custom_nh_match_score as match_score",
			"custom_nh_match_details as match_details",
			"creation",
		],
		filters=[open_status],
		order_by="creation desc",
		limit=page_size(limit, 10),
	)
	return {
		"new": count(JOB_APPLICANT, [open_status, ["creation", ">=", since]]) if since else 0,
		"rows": [_review_row(row, since) for row in rows],
	}


def _review_row(row: frappe._dict, since) -> dict:
	details = row.pop("match_details")
	return {
		**row,
		# No provider result means no score. A Percent column stores empty as 0.
		"match_score": row.match_score if details else None,
		"is_new": bool(since) and get_datetime(row.creation) >= since,
	}


@frappe.whitelist(methods=["GET"])
def get_tasks(limit: int = 5) -> dict:
	"""The user's open hiring ToDos: dated ones by due date first, then undated ones, newest first.

	A hiring ToDo is linked to a recruitment document (`HIRING_TASK`) or to none, like
	the ones the card's Add creates. ToDos from CRM, Helpdesk or Projects are left out.
	"""
	check_read(TODO)
	size = page_size(limit, 20)
	base = _my_open_tasks()
	fields = ["name", "description", "date", "priority", "reference_type", "reference_name"]
	rows = frappe.get_list(
		TODO,
		fields=fields,
		filters=[*base, ["date", "is", "set"]],
		or_filters=HIRING_TASK,
		order_by="date asc, creation asc",
		limit=size,
	)
	if len(rows) < size:
		rows += frappe.get_list(
			TODO,
			fields=fields,
			filters=[*base, ["date", "is", "not set"]],
			or_filters=HIRING_TASK,
			order_by="creation desc",
			limit=size - len(rows),
		)

	titles = _reference_titles(rows)
	return {
		"total": count(TODO, base, HIRING_TASK),
		"overdue": count(TODO, [*base, ["date", "<", getdate(today())]], HIRING_TASK),
		"rows": [
			{
				"name": row.name,
				"title": _task_title(row.description),
				"date": row.date,
				"priority": row.priority,
				"reference_type": row.reference_type,
				"reference_name": row.reference_name,
				"reference_title": titles.get((row.reference_type, row.reference_name)),
			}
			for row in rows
		],
	}


@frappe.whitelist(methods=["GET"])
def get_offers(limit: int = 3) -> dict:
	"""Submitted offers waiting for a reply, oldest first, and the replies of the last 90 days."""
	check_read(JOB_OFFER)
	current = getdate(today())
	awaiting = [["status", "=", JOB_OFFER_AWAITING], SUBMITTED]
	rows = frappe.get_list(
		JOB_OFFER,
		fields=["name", "job_applicant", "applicant_name", "designation", "offer_date"],
		filters=awaiting,
		order_by="offer_date asc",
		limit=page_size(limit, 10),
	)
	since = current - timedelta(days=OFFER_HISTORY_DAYS - 1)
	history = count_by(JOB_OFFER, "status", [SUBMITTED, ["offer_date", ">=", since]])
	settings = get_settings()
	expiry_days = cint(settings.offer_expiry_days)
	return {
		"waiting": count(JOB_OFFER, awaiting),
		"can_nudge": bool(settings.offer_reminder_template),
		"rows": [
			{
				**row,
				"days_waiting": (current - getdate(row.offer_date)).days if row.offer_date else None,
				"expires_in": (getdate(row.offer_date) + timedelta(days=expiry_days) - current).days
				if expiry_days and row.offer_date
				else None,
			}
			for row in rows
		],
		"history_days": OFFER_HISTORY_DAYS,
		"history": {
			"accepted": history.get(JOB_OFFER_ACCEPTED, 0),
			"rejected": history.get(JOB_OFFER_REJECTED, 0),
			"waiting": history.get(JOB_OFFER_AWAITING, 0),
		},
	}


@frappe.whitelist(methods=["GET"])
def get_pending_feedback(limit: int = 5) -> dict:
	"""Panel members who have not submitted feedback for an interview that took place,
	most late first, and how long feedback took on average in the last 90 days."""
	check_read(INTERVIEW)
	current = getdate(today())
	interviews = _held_interviews()
	submitted = submitted_feedback([row.name for row in interviews])
	panels = interview_panels([row.name for row in interviews])

	missing = [
		(row, interviewer)
		for row in interviews
		for interviewer in panels.get(row.name, [])
		if (row.name, interviewer) not in submitted
	]
	missing.sort(key=lambda item: item[0].scheduled_on)
	shown = missing[: page_size(limit, 20)]
	people = user_info(interviewer for _row, interviewer in shown)
	return {
		"total": len(missing),
		"can_remind": bool(
			frappe.db.get_single_value(HR_SETTINGS, "feedback_reminder_notification_template")
		),
		"overdue": sum(1 for row, _interviewer in missing if getdate(row.scheduled_on) < current),
		"avg_days_to_submit": _average_feedback_days()
		if frappe.has_permission(INTERVIEW_FEEDBACK, "read")
		else None,
		"rows": [
			{
				**_interview_row(row),
				"interviewer": people.get(interviewer) or {"user": interviewer, "full_name": interviewer},
				"days_late": (current - getdate(row.scheduled_on)).days,
			}
			for row, interviewer in shown
		],
	}


@frappe.whitelist(methods=["GET"])
def get_evaluations() -> dict:
	"""Interviews that took place and wait for a decision, with how much of the panel
	has submitted feedback. The newest first."""
	check_read(INTERVIEW)
	interviews = _held_interviews()
	names = [row.name for row in interviews]
	submitted = submitted_feedback(names)
	panels = interview_panels(names)

	rows = []
	for row in reversed(interviews):
		panel = panels.get(row.name, [])
		rows.append(
			{
				**_interview_row(row),
				"panel": len(panel),
				"submitted": sum(1 for interviewer in panel if (row.name, interviewer) in submitted),
			}
		)
	ready = [row for row in rows if row["panel"] and row["submitted"] >= row["panel"]]
	return {
		"counts": {"all": len(rows), "waiting": len(rows) - len(ready), "ready": len(ready)},
		"rows": rows[:MAX_EVALUATION_ROWS],
	}


@frappe.whitelist(methods=["GET"])
def get_time_off() -> dict:
	"""The user's leave balances, from HRMS. Empty when the user is not an active employee."""
	check_read(LEAVE_APPLICATION)
	from hrms.hr.doctype.leave_application.leave_application import get_leave_details

	# The user's own Employee record.
	employee = frappe.db.get_value(EMPLOYEE, {"user_id": frappe.session.user, "status": "Active"}, "name")
	if not employee:
		return {"employee": None, "rows": []}

	allocation = get_leave_details(employee, today()).get("leave_allocation") or {}
	return {
		"employee": employee,
		"rows": [
			{
				"leave_type": leave_type,
				"remaining": details.get("remaining_leaves"),
				"total": details.get("total_leaves"),
			}
			for leave_type, details in allocation.items()
		],
	}


@frappe.whitelist(methods=["POST"])
def nudge_offer(name: str) -> None:
	"""Email the candidate the Job Offer Reminder Template of Next Hire Settings, about
	an offer waiting for a reply. At most once a day per offer."""
	frappe.has_permission(JOB_OFFER, "email", doc=name, throw=True)
	template = get_settings().offer_reminder_template
	if not template:
		frappe.throw(_("Set a Job Offer Reminder Template in Next Hire Settings first"))
	offer = frappe.get_doc(JOB_OFFER, name)
	if offer.docstatus != 1 or offer.status != JOB_OFFER_AWAITING:
		frappe.throw(_("Only an offer waiting for a reply can be nudged"))
	if not offer.applicant_email:
		frappe.throw(_("The offer has no candidate email"))
	_check_once_a_day(JOB_OFFER, name, offer.applicant_email)
	send_template(template, [offer.applicant_email], offer.as_dict(), JOB_OFFER, name)


@frappe.whitelist(methods=["POST"])
def remind_feedback(interview: str, interviewer: str) -> None:
	"""Email one panel member the stock HRMS feedback reminder template (HR Settings),
	for an interview they have not given feedback on. At most once a day per person
	and interview."""
	frappe.has_permission(INTERVIEW, "email", doc=interview, throw=True)
	template = frappe.db.get_single_value(HR_SETTINGS, "feedback_reminder_notification_template")
	if not template:
		frappe.throw(_("Set the Interview Feedback Reminder template in HR Settings first"))
	if interviewer not in interview_panels([interview]).get(interview, []):
		frappe.throw(_("{0} is not on the panel of this interview").format(interviewer))
	if (interview, interviewer) in submitted_feedback([interview]):
		frappe.throw(_("{0} has already given feedback").format(interviewer))
	email = frappe.db.get_value(USER, interviewer, "email")
	if not email:
		frappe.throw(_("{0} has no email address").format(interviewer))
	_check_once_a_day(INTERVIEW, interview, email)
	doc = frappe.get_doc(INTERVIEW, interview)
	send_template(template, [email], doc.as_dict(), INTERVIEW, interview)


def _check_once_a_day(doctype: str, name: str, email: str) -> None:
	"""Refuse a second reminder to the same person about the same document within a day."""
	since = now_datetime() - timedelta(days=1)
	if frappe.db.exists(
		COMMUNICATION,
		{
			"reference_doctype": doctype,
			"reference_name": name,
			"sent_or_received": "Sent",
			"recipients": ["like", f"%{email}%"],
			"creation": [">=", since],
		},
	):
		frappe.throw(_("A reminder was already sent to {0} in the last 24 hours").format(email))


def _accepted_invites(interview_names: list[str]) -> set[tuple[str, str]]:
	"""The (interview, interviewer) pairs who accepted the calendar invite.

	Reads the stock Event linked to the interview (`reference_doctype` Interview) and
	its participants marked Attending "Yes". Event and its participants are read
	without their permissions, the same as `submitted_feedback`: only who accepted
	is returned, for interviews the user can read.
	"""
	if not interview_names:
		return set()
	events = {
		row.name: row.reference_docname
		for row in frappe.get_all(
			EVENT,
			fields=["name", "reference_docname"],
			filters={"reference_doctype": INTERVIEW, "reference_docname": ["in", interview_names]},
		)
	}
	if not events:
		return set()
	rows = frappe.get_all(
		EVENT_PARTICIPANTS,
		fields=["parent", "email"],
		filters={"parent": ["in", list(events)], "parenttype": EVENT, "attending": EVENT_ATTENDING},
	)
	emails = {row.email for row in rows if row.email}
	users = (
		dict(
			frappe.get_all(
				USER, fields=["email", "name"], filters={"email": ["in", list(emails)]}, as_list=True
			)
		)
		if emails
		else {}
	)
	return {(events[row.parent], users.get(row.email, row.email)) for row in rows}


# Interview fields every interview row shows. The applicant name and job title come
# from the linked documents.
_INTERVIEW_FIELDS = [
	"name",
	"job_applicant",
	"job_applicant.applicant_name as applicant_name",
	"job_opening",
	"job_opening.job_title as job_title",
	"interview_type",
	"scheduled_on",
]


def _interview_row(row: frappe._dict) -> dict:
	return {
		"name": row.name,
		"job_applicant": row.job_applicant,
		"applicant_name": row.applicant_name or row.job_applicant,
		"job_opening": row.job_opening,
		"job_title": row.job_title,
		"interview_type": row.interview_type,
		"date": row.scheduled_on,
	}


def _held_interviews() -> list[frappe._dict]:
	"""Interviews of the last REVIEW_WINDOW_DAYS that have ended and wait for a decision, oldest first."""
	now = now_datetime()
	current = now.date()
	window = Period(current - timedelta(days=REVIEW_WINDOW_DAYS - 1), current)
	interviews = frappe.get_list(
		INTERVIEW,
		fields=[*_INTERVIEW_FIELDS, "to_time"],
		filters=[
			window.date_filter("scheduled_on"),
			["status", "in", INTERVIEW_UNDECIDED],
			NOT_CANCELLED,
		],
		order_by="scheduled_on asc, to_time asc",
		limit=MAX_REVIEW_INTERVIEWS,
	)
	return [row for row in interviews if _ended(row, now)]


def _ended(interview: frappe._dict, now: datetime) -> bool:
	day = getdate(interview.scheduled_on)
	if day != now.date():
		return day < now.date()
	end = _as_time(interview.to_time)
	return end is not None and datetime.combine(day, end) <= now


def _average_feedback_days() -> float | None:
	"""Average days from the interview to its submitted feedback, for feedback of the last 90 days."""
	since = getdate(today()) - timedelta(days=FEEDBACK_HISTORY_DAYS - 1)
	rows = frappe.get_list(
		INTERVIEW_FEEDBACK,
		fields=["creation", "interview.scheduled_on as scheduled_on"],
		filters=[SUBMITTED, ["creation", ">=", f"{since} 00:00:00"]],
		order_by=None,
	)
	days = [
		max((getdate(row.creation) - getdate(row.scheduled_on)).days, 0) for row in rows if row.scheduled_on
	]
	return round(sum(days) / len(days), 1) if days else None


def _reference_titles(tasks: list[frappe._dict]) -> dict[tuple[str, str], str]:
	"""The title of each document a task points to, when its doctype has a title field
	and the user can read it."""
	by_doctype = defaultdict(set)
	for task in tasks:
		if task.reference_type and task.reference_name:
			by_doctype[task.reference_type].add(task.reference_name)

	titles = {}
	for doctype, names in by_doctype.items():
		title_field = frappe.get_meta(doctype).title_field
		if not title_field or title_field == "name" or not frappe.has_permission(doctype, "read"):
			continue
		for row in frappe.get_list(
			doctype, fields=["name", title_field], filters=[["name", "in", list(names)]], order_by=None
		):
			titles[(doctype, row.name)] = row.get(title_field)
	return titles


# With `_my_open_tasks`, as or_filters: a ToDo linked to a hiring document or to none.
HIRING_TASK = [["reference_type", "in", HIRING_DOCTYPES], ["reference_type", "is", "not set"]]


def _my_open_tasks() -> list:
	return [["allocated_to", "=", frappe.session.user], ["status", "=", TODO_OPEN]]


def _task_title(description: str | None) -> str:
	text = " ".join(strip_html(description or "").split())
	return text if len(text) <= TASK_TITLE_LENGTH else text[: TASK_TITLE_LENGTH - 1] + "…"


def _calendar_week(day: date) -> Period:
	"""Monday to Sunday of the week the day is in."""
	start = day - timedelta(days=day.weekday())
	return Period(start, start + timedelta(days=6))


def _count_applicants(period: Period) -> int:
	return count(JOB_APPLICANT, [period.datetime_filter("creation")])


def _count_interviews(period: Period) -> int:
	return count(
		INTERVIEW,
		[period.date_filter("scheduled_on"), ["status", "!=", INTERVIEW_CANCELLED], NOT_CANCELLED],
	)


def _count_hires(period: Period) -> int:
	"""Candidates who joined in the period: an Employee linked to their Job Applicant."""
	return count(EMPLOYEE, [["job_applicant", "is", "set"], period.date_filter("date_of_joining")])


def _can_read(doctype: str) -> bool:
	return bool(frappe.has_permission(doctype, "read"))


def _metric(value, previous) -> dict:
	return {"value": value, "previous": previous}


def _as_time(value) -> time | None:
	if value is None or value == "":
		return None
	if isinstance(value, time):
		return value
	if isinstance(value, timedelta):
		return (datetime.min + value).time()
	return get_datetime(f"2000-01-01 {value}").time()


def _time(value) -> str | None:
	"""A Time field as HH:MM."""
	parsed = _as_time(value)
	return parsed.strftime("%H:%M") if parsed else None
