"""Jobs page endpoints. The Home jobs card uses `get_jobs` too.

A job's state comes from stock Job Opening fields: Published (Open and Publish on
the website set), Not published (Open, Publish not set) and Closed.
"""

from collections import Counter, defaultdict
from datetime import timedelta

import frappe
from frappe import _
from frappe.query_builder import Case, CustomFunction, Order
from frappe.query_builder import functions as fn
from frappe.utils import cint, getdate, today

from next_hire.constants import (
	INTERVIEW,
	INTERVIEW_CANCELLED,
	JOB_APPLICANT,
	JOB_APPLICANT_CLOSED,
	JOB_APPLICANT_HIRED,
	JOB_OFFER,
	JOB_OFFER_CANCELLED,
	JOB_OPENING,
	JOB_OPENING_CLOSED,
	JOB_OPENING_OPEN,
)
from next_hire.utils import (
	COUNT,
	NOT_CANCELLED,
	active_statuses,
	applicant_statuses,
	check_read,
	count,
	page_size,
	posted_on,
)

# Filters for each state. "open" is Published and Not published together.
STATES = {
	"open": [["status", "=", JOB_OPENING_OPEN]],
	"published": [["status", "=", JOB_OPENING_OPEN], ["publish", "=", 1]],
	"not_published": [["status", "=", JOB_OPENING_OPEN], ["publish", "=", 0]],
	"closed": [["status", "=", JOB_OPENING_CLOSED]],
}
SORTS = ("days_open", "newest", "title")
# Applicants of the last this many days count as new.
NEW_APPLICANT_DAYS = 7
DateDiff = CustomFunction("DATEDIFF", ["end", "start"])
Greatest = CustomFunction("GREATEST", ["first", "second"])


def _days_between(start, end):
	"""Whole days from `start` to `end`, both dates. MariaDB has DATEDIFF. PostgreSQL
	has none, but subtracting two dates gives the days."""
	if frappe.db.db_type == "postgres":
		return end - start
	return DateDiff(end, start)


JOB_FIELDS = [
	"name",
	"job_title",
	"status",
	"publish",
	"department",
	"location",
	"employment_type",
	"vacancies",
	"posted_on",
	"creation",
	"closed_on",
	"modified",
]


@frappe.whitelist(methods=["GET"])
def get_summary() -> dict:
	"""Jobs per state for the tabs, and the totals in the page subtitle."""
	check_read(JOB_OPENING)
	tabs = Counter()
	for row in frappe.get_list(
		JOB_OPENING, fields=["status", "publish", COUNT], group_by="status, publish", order_by=None
	):
		tabs["all"] += row.count
		tabs[_state(row)] += row.count

	open_jobs = frappe.get_list(
		JOB_OPENING, fields=["name", "vacancies"], filters=STATES["open"], order_by=None
	)
	summary = {
		"tabs": {state: tabs.get(state, 0) for state in ("all", "published", "not_published", "closed")},
		"openings": sum(cint(job.vacancies) for job in open_jobs),
		"filled": None,
		"active": None,
	}
	if frappe.has_permission(JOB_APPLICANT, "read"):
		statuses = applicant_statuses([job.name for job in open_jobs])
		summary["filled"] = sum(counts.get(JOB_APPLICANT_HIRED, 0) for counts in statuses.values())
		summary["active"] = sum(_active(counts) for counts in statuses.values())
	return summary


@frappe.whitelist(methods=["GET"])
def get_jobs(
	state: str | None = None,
	search: str | None = None,
	department: str | None = None,
	sort: str = "days_open",
	limit: int = 20,
	offset: int = 0,
) -> dict:
	"""One page of jobs with their candidate pipeline.

	The candidate numbers are None when the user cannot read the doctype they count:
	Job Applicant (pipeline, filled, new, last activity), Interview and Job Offer.
	"""
	check_read(JOB_OPENING)
	if sort not in SORTS:
		frappe.throw(_("Unknown sort: {0}").format(sort))

	filters = _filters(state, search, department)
	current = getdate(today())
	page = _page(filters, sort, current, page_size(limit), max(cint(offset), 0))
	for job in page:
		job.days_open = _days_open(job, current)
	return {
		"total": count(JOB_OPENING, filters),
		"statuses": active_statuses(),
		"departments": _departments(),
		"rows": _rows(page, current),
	}


def _rows(jobs: list[frappe._dict], current) -> list[dict]:
	names = [job.name for job in jobs]
	can_read_applicants = frappe.has_permission(JOB_APPLICANT, "read")
	statuses = applicant_statuses(names) if can_read_applicants else {}
	new = _new_applicants(names, current) if can_read_applicants else {}
	last = _last_applications(names) if can_read_applicants else {}
	interviewed = _interviewed(names) if frappe.has_permission(INTERVIEW, "read") else None
	offered = _offered(names) if frappe.has_permission(JOB_OFFER, "read") else None

	rows = []
	for job in jobs:
		counts = statuses.get(job.name, Counter())
		activity = max(filter(None, [job.modified, last.get(job.name)]))
		rows.append(
			{
				"name": job.name,
				"title": job.job_title,
				"state": _state(job),
				"department": job.department,
				"location": job.location,
				"employment_type": job.employment_type,
				"vacancies": cint(job.vacancies),
				"days_open": job.days_open,
				"last_activity": activity,
				"applied": sum(counts.values()) if can_read_applicants else None,
				"active": _active(counts) if can_read_applicants else None,
				"filled": counts.get(JOB_APPLICANT_HIRED, 0) if can_read_applicants else None,
				"pipeline": {status: n for status, n in counts.items() if status not in JOB_APPLICANT_CLOSED}
				if can_read_applicants
				else None,
				"new": new.get(job.name, 0) if can_read_applicants else None,
				"interviewed": len(interviewed.get(job.name, ())) if interviewed is not None else None,
				"offered": offered.get(job.name, 0) if offered is not None else None,
			}
		)
	return rows


def _filters(state: str | None, search: str | None, department: str | None) -> list:
	if state and state not in STATES:
		frappe.throw(_("Unknown job state: {0}").format(state))
	filters = list(STATES[state]) if state else []
	if search and search.strip():
		filters.append(["job_title", "like", f"%{search.strip()}%"])
	if department:
		filters.append(["department", "=", department])
	return filters


def _page(filters: list, sort: str, current, limit: int, offset: int) -> list[frappe._dict]:
	"""One page of jobs, sorted and paged by the database.

	The sort keys are `posted_on()` and `_days_open()` written in SQL, so the order
	matches the days shown in each row. `current` is the site's date, passed in
	instead of CURDATE(), which is the database server's date. Every sort ends on
	the name, so the order is total and pages never repeat or skip a job.

	`frappe.get_list` cannot order by an expression, so this uses the query builder
	from `frappe.qb.get_query(..., ignore_permissions=False)`, which adds the same
	permission conditions as `frappe.get_list`.
	"""
	job = frappe.qb.DocType(JOB_OPENING)
	query = frappe.qb.get_query(JOB_OPENING, fields=JOB_FIELDS, filters=filters, ignore_permissions=False)
	posted = fn.Coalesce(job.posted_on, job.creation)
	if sort == "title":
		query = query.orderby(fn.Lower(fn.Coalesce(job.job_title, ""))).orderby(job.name)
	elif sort == "newest":
		query = query.orderby(posted, order=Order.desc).orderby(job.name, order=Order.desc)
	else:
		# Open longest first. Closed jobs follow, by the days they were open.
		end = (
			Case()
			.when(job.status == JOB_OPENING_CLOSED, fn.Date(fn.Coalesce(job.closed_on, job.modified)))
			.else_(str(current))
		)
		days_open = Greatest(_days_between(fn.Date(posted), end), 0)
		query = (
			query.orderby(job.status != JOB_OPENING_OPEN)
			.orderby(days_open, order=Order.desc)
			.orderby(job.name)
		)
	return query.limit(limit).offset(offset).run(as_dict=True)


def _state(job: frappe._dict) -> str:
	if job.status == JOB_OPENING_CLOSED:
		return "closed"
	return "published" if cint(job.publish) else "not_published"


def _days_open(job: frappe._dict, current) -> int:
	"""Days from the posted date to today, or to the closed date for a closed job."""
	posted = getdate(posted_on(job))
	end = current
	if job.status == JOB_OPENING_CLOSED:
		end = getdate(job.closed_on or job.modified)
	return max((end - posted).days, 0)


def _active(counts: Counter) -> int:
	return sum(n for status, n in counts.items() if status not in JOB_APPLICANT_CLOSED)


def _new_applicants(job_names: list[str], current) -> dict[str, int]:
	if not job_names:
		return {}
	since = current - timedelta(days=NEW_APPLICANT_DAYS - 1)
	return {
		row.job_title: cint(row.count)
		for row in frappe.get_list(
			JOB_APPLICANT,
			fields=["job_title", COUNT],
			filters=[["job_title", "in", job_names], ["creation", ">=", f"{since} 00:00:00"]],
			group_by="job_title",
			order_by=None,
		)
	}


def _last_applications(job_names: list[str]) -> dict:
	if not job_names:
		return {}
	return {
		row.job_title: row.last
		for row in frappe.get_list(
			JOB_APPLICANT,
			fields=["job_title", {"MAX": "creation", "as": "last"}],
			filters=[["job_title", "in", job_names]],
			group_by="job_title",
			order_by=None,
		)
	}


def _interviewed(job_names: list[str]) -> dict[str, set]:
	"""Per job, the applicants who have an interview that is not cancelled."""
	interviewed = defaultdict(set)
	if not job_names:
		return interviewed
	for row in frappe.get_list(
		INTERVIEW,
		fields=["job_opening", "job_applicant"],
		filters=[["job_opening", "in", job_names], ["status", "!=", INTERVIEW_CANCELLED], NOT_CANCELLED],
		order_by=None,
	):
		interviewed[row.job_opening].add(row.job_applicant)
	return interviewed


def _offered(job_names: list[str]) -> Counter:
	"""Offers per job, not cancelled. A Job Offer links the applicant, and the applicant links the job."""
	if not job_names:
		return Counter()
	rows = frappe.get_list(
		JOB_OFFER,
		fields=["job_applicant.job_title as job"],
		filters=[
			["job_applicant.job_title", "in", job_names],
			["status", "!=", JOB_OFFER_CANCELLED],
			NOT_CANCELLED,
		],
		order_by=None,
	)
	return Counter(row.job for row in rows)


def _departments() -> list[str]:
	return sorted(
		name
		for name in frappe.get_list(
			JOB_OPENING,
			filters=[["department", "is", "set"]],
			pluck="department",
			distinct=True,
			order_by=None,
		)
		if name
	)
