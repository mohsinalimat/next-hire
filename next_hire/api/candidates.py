"""Candidates page endpoints: the list, the board columns and the stage counts.

A candidate's stage is the Job Applicant status. The stages are the status options of
the site, so a status that a site adds gets its own tab and board column.

Without a job, the page shows the candidates of open jobs. With a job, it shows that
job's candidates, also when the job is closed.
"""

import json

import frappe
from frappe import _
from frappe.query_builder import Order
from frappe.query_builder import functions as fn
from frappe.utils import cint, flt, getdate, today

from next_hire.constants import (
	INTERVIEW,
	INTERVIEW_UNDECIDED,
	JOB_APPLICANT,
	JOB_APPLICANT_CLOSED,
	JOB_APPLICANT_REJECTED,
	JOB_OFFER,
	JOB_OFFER_AWAITING,
	JOB_OPENING,
	JOB_OPENING_OPEN,
)
from next_hire.utils import (
	COUNT,
	NOT_CANCELLED,
	SUBMITTED,
	applicant_status_options,
	check_read,
	count,
	page_size,
	user_info,
)

SORTS = {
	"last_activity": "modified desc",
	"applied": "creation desc",
	"name": "applicant_name asc",
}
MAX_JOB_OPTIONS = 20

RATING_STARS = 5

CONDITIONS = {
	"rating": ("applicant_rating", ("=", ">=", "<=")),
	"source": ("source", ("=", "!=")),
	"applied_on": ("creation", ("between", "=", ">", "<")),
}

FIELDS = [
	"name",
	"applicant_name",
	"designation",
	"job_title",
	"job_title.job_title as job_name",
	"status",
	"source",
	"applicant_rating",
	"creation",
	"modified",
	"_assign",
]


@frappe.whitelist(methods=["GET"])
def get_candidates(
	job: str | None = None,
	status: str | None = None,
	search: str | None = None,
	conditions: str | list | None = None,
	sort: str = "last_activity",
	limit: int = 20,
	offset: int = 0,
) -> dict:
	"""One page of candidates. Without a status, the active candidates (not Accepted or Rejected)."""
	check_read(JOB_APPLICANT)
	if sort not in SORTS:
		frappe.throw(_("Unknown sort: {0}").format(sort))

	filters = [*_filters(job, conditions), _status_filter(status)]
	or_filters = _search_filters(search)
	rows = frappe.get_list(
		JOB_APPLICANT,
		fields=FIELDS,
		filters=filters,
		or_filters=or_filters,
		order_by=f"{SORTS[sort]}, name desc",
		start=max(cint(offset), 0),
		limit=page_size(limit),
	)
	return {
		"total": count(JOB_APPLICANT, filters, or_filters=or_filters),
		"rows": _rows(rows),
	}


@frappe.whitelist(methods=["GET"])
def get_stages(
	job: str | None = None,
	search: str | None = None,
	conditions: str | list | None = None,
) -> dict:
	"""Candidates per stage, with the same filters as the list."""
	check_read(JOB_APPLICANT)
	counts = {
		row.status: cint(row.count)
		for row in frappe.get_list(
			JOB_APPLICANT,
			fields=["status", COUNT],
			filters=_filters(job, conditions),
			or_filters=_search_filters(search),
			group_by="status",
			order_by=None,
		)
	}
	# Rejected candidates are out of the process, so their tab comes last.
	options = applicant_status_options()
	ordered = [status for status in options if status != JOB_APPLICANT_REJECTED]
	ordered += [JOB_APPLICANT_REJECTED] if JOB_APPLICANT_REJECTED in options else []
	return {
		"stages": [{"status": status, "count": counts.get(status, 0)} for status in ordered],
		"active": sum(n for status, n in counts.items() if status not in JOB_APPLICANT_CLOSED),
	}


@frappe.whitelist(methods=["GET"])
def get_job_options(search: str | None = None, selected: str | None = None, limit: int = 10) -> dict:
	"""The job menu: at most `limit` open jobs, newest posted first, with the active
	candidates of each. A search by job title finds the others. The selected job is
	always included, also when it is closed.

	Only the listed jobs are counted, in one grouped query, so the menu costs the
	same with 10 open jobs or 1,000. `total` is the number of open jobs.
	"""
	check_read(JOB_APPLICANT)
	if not frappe.has_permission(JOB_OPENING, "read"):
		return {"total": None, "jobs": []}

	filters = [["status", "=", JOB_OPENING_OPEN]]
	if search and search.strip():
		filters.append(["job_title", "like", f"%{search.strip()}%"])

	opening = frappe.qb.DocType(JOB_OPENING)
	jobs = (
		frappe.qb.get_query(
			JOB_OPENING, fields=["name", "job_title"], filters=filters, ignore_permissions=False
		)
		.orderby(fn.Coalesce(opening.posted_on, opening.creation), order=Order.desc)
		.orderby(opening.name, order=Order.desc)
		.limit(page_size(limit, MAX_JOB_OPTIONS))
		.run(as_dict=True)
	)
	if selected and selected not in {row.name for row in jobs}:
		jobs += frappe.get_list(
			JOB_OPENING, fields=["name", "job_title"], filters=[["name", "=", selected]], order_by=None
		)

	names = [row.name for row in jobs]
	counts = (
		{
			row.job_title: cint(row.count)
			for row in frappe.get_list(
				JOB_APPLICANT,
				fields=["job_title", COUNT],
				filters=[["job_title", "in", names], ["status", "not in", JOB_APPLICANT_CLOSED]],
				group_by="job_title",
				order_by=None,
			)
		}
		if names
		else {}
	)
	return {
		"total": count(JOB_OPENING, [["status", "=", JOB_OPENING_OPEN]]),
		"jobs": [
			{"name": row.name, "title": row.job_title or row.name, "count": counts.get(row.name, 0)}
			for row in jobs
		],
	}


def _rows(rows: list[frappe._dict]) -> list[dict]:
	names = [row.name for row in rows]
	steps = _next_steps(names)
	owners = {row.name: _first_assignee(row._assign) for row in rows}
	people = user_info(owners.values())
	return [
		{
			"name": row.name,
			"applicant_name": row.applicant_name,
			"designation": row.designation,
			"job_opening": row.job_title,
			"job_title": row.job_name or row.job_title,
			"status": row.status,
			"source": row.source,
			"rating": flt(row.applicant_rating) * RATING_STARS if row.applicant_rating else None,
			"applied_on": row.creation,
			"last_activity": row.modified,
			"next_step": steps.get(row.name),
			"owner": people.get(owners[row.name]),
		}
		for row in rows
	]


def _filters(job: str | None, conditions: str | list | None) -> list:
	filters = [["job_title", "=", job]] if job else [["job_title.status", "=", JOB_OPENING_OPEN]]
	for key, operator, value in _parse_conditions(conditions):
		fieldname = CONDITIONS[key][0]
		if key == "rating":
			filters.append([fieldname, operator, flt(value) / RATING_STARS])
		elif key == "applied_on" and operator == "between":
			start, end = _date_range(value)
			filters.append([fieldname, "between", [f"{start} 00:00:00", f"{end} 23:59:59.999999"]])
		elif key == "applied_on":
			day = getdate(value)
			if operator == "=":
				filters.append([fieldname, "between", [f"{day} 00:00:00", f"{day} 23:59:59.999999"]])
			elif operator == ">":
				filters.append([fieldname, ">", f"{day} 23:59:59.999999"])
			else:
				filters.append([fieldname, "<", f"{day} 00:00:00"])
		else:
			filters.append([fieldname, operator, value])
	return filters


def _date_range(value) -> tuple:
	"""Two dates, sent as a list or as "from,to". Whole days, both included."""
	parts = value if isinstance(value, list | tuple) else str(value).split(",")
	if len(parts) != 2 or not all(parts):
		frappe.throw(_("A date range needs a start and an end date"))
	start, end = getdate(parts[0]), getdate(parts[1])
	if start > end:
		frappe.throw(_("The start date must be on or before the end date"))
	return start, end


def _parse_conditions(conditions: str | list | None) -> list[tuple[str, str, object]]:
	"""The filter menu's [field, operator, value] rows, checked against CONDITIONS."""
	if not conditions:
		return []
	rows = frappe.parse_json(conditions) if isinstance(conditions, str) else conditions
	parsed = []
	for row in rows or []:
		if not isinstance(row, list | tuple) or len(row) != 3:
			frappe.throw(_("A filter needs a field, an operator and a value"))
		key, operator, value = row
		if key not in CONDITIONS or operator not in CONDITIONS[key][1]:
			frappe.throw(_("Unknown filter: {0} {1}").format(key, operator))
		if value in (None, ""):
			continue
		parsed.append((key, operator, value))
	return parsed


def _status_filter(status: str | None) -> list:
	if status:
		return ["status", "=", status]
	return ["status", "not in", JOB_APPLICANT_CLOSED]


def _search_filters(search: str | None) -> list | None:
	if not search or not search.strip():
		return None
	pattern = f"%{search.strip()}%"
	return [["applicant_name", "like", pattern], ["email_id", "like", pattern]]


def _next_steps(applicant_names: list[str]) -> dict[str, dict]:
	"""What each candidate waits for, from their interviews and offers:

	1. feedback: an interview took place and waits for a decision.
	2. interview: the next interview, today or later.
	3. offer: a submitted offer waits for a reply.
	"""
	if not applicant_names:
		return {}
	current = getdate(today())
	steps = {}

	if frappe.has_permission(INTERVIEW, "read"):
		upcoming, waiting = {}, {}
		for row in frappe.get_list(
			INTERVIEW,
			fields=["job_applicant", "interview_type", "scheduled_on"],
			filters=[
				["job_applicant", "in", applicant_names],
				["status", "in", INTERVIEW_UNDECIDED],
				NOT_CANCELLED,
			],
			order_by="scheduled_on asc",
		):
			step = {"label": row.interview_type, "date": row.scheduled_on}
			if getdate(row.scheduled_on) >= current:
				upcoming.setdefault(row.job_applicant, {"kind": "interview", **step})
			else:
				waiting.setdefault(row.job_applicant, {"kind": "feedback", **step})
		steps = {**upcoming, **waiting}

	if frappe.has_permission(JOB_OFFER, "read"):
		for applicant in frappe.get_list(
			JOB_OFFER,
			filters=[
				["job_applicant", "in", applicant_names],
				["status", "=", JOB_OFFER_AWAITING],
				SUBMITTED,
			],
			pluck="job_applicant",
			order_by=None,
		):
			steps.setdefault(applicant, {"kind": "offer", "label": None, "date": None})
	return steps


def _first_assignee(assign: str | None) -> str | None:
	"""The first user a document is assigned to, from the standard `_assign` column."""
	if not assign:
		return None
	try:
		users = json.loads(assign)
	except ValueError:
		return None
	return users[0] if isinstance(users, list) and users else None
