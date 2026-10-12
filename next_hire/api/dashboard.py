"""Dashboard endpoints, one per card, so each card loads on its own.

Each endpoint checks read permission on every doctype its card counts. Every
query goes through `frappe.get_list`, so the user's role permissions, user
permissions and permission query conditions apply: a row the user cannot read is not counted.
"""

from collections import Counter, defaultdict
from datetime import date

import frappe
from frappe import _
from frappe.utils import cint, getdate, now_datetime, today

from next_hire.constants import (
	INTERVIEW,
	INTERVIEW_CANCELLED,
	INTERVIEW_CLEARED,
	JOB_APPLICANT,
	JOB_APPLICANT_CLOSED,
	JOB_APPLICANT_HIRED,
	JOB_OFFER,
	JOB_OFFER_ACCEPTED,
	JOB_OFFER_CANCELLED,
	JOB_OFFER_REJECTED,
	JOB_OPENING,
	JOB_OPENING_OPEN,
)
from next_hire.utils import (
	COUNT,
	NOT_CANCELLED,
	SUBMITTED,
	Period,
	bucket,
	buckets,
	count,
	count_by,
	posted_filters,
	week_ends,
)

# Up to this many days the applications chart shows weeks, above it months.
WEEK_GRAIN_MAX_DAYS = 31
MAX_TIME_TO_FILL_LINES = 6
# Hires by department shows this many rows. The last one is "Others" when there are more.
MAX_DEPARTMENT_ROWS = 7
# Interview types past this many share one "Other interviews" column.
MAX_PIPELINE_STAGES = 5
MAX_TABLE_ROWS = 100
# Applicant names per `in` filter, so a large cohort stays a reasonable query.
IN_FILTER_CHUNK = 1000


@frappe.whitelist(methods=["GET"])
def get_summary(from_date: str | None = None, to_date: str | None = None) -> dict:
	"""KPI tiles. A tile is None when the user cannot read its doctype."""
	_check_read(JOB_APPLICANT)
	period = Period.from_args(from_date, to_date)
	previous = period.previous
	summary = {
		"applications": _metric(_count_applications(period), _count_applications(previous)),
		"open_jobs": None,
		"hires": None,
		"avg_time_to_hire": None,
		"offer_acceptance_rate": None,
	}

	if frappe.has_permission(JOB_OPENING, "read"):
		summary["open_jobs"] = _metric(_count_open_jobs(period.end), _count_open_jobs(previous.end))

	if frappe.has_permission(JOB_OFFER, "read"):
		hires, previous_hires = _get_hires(period), _get_hires(previous)
		summary["hires"] = _metric(len(hires), len(previous_hires))
		summary["avg_time_to_hire"] = _metric(_average_days(hires), _average_days(previous_hires))
		summary["offer_acceptance_rate"] = _metric(_acceptance_rate(period), _acceptance_rate(previous))

	return summary


@frappe.whitelist(methods=["GET"])
def get_applications(from_date: str | None = None, to_date: str | None = None) -> dict:
	"""Applications per week (short periods) or per month."""
	_check_read(JOB_APPLICANT)
	period = Period.from_args(from_date, to_date)
	created = frappe.get_list(
		JOB_APPLICANT, filters=[period.datetime_filter("creation")], pluck="creation", order_by=None
	)
	grain = "week" if period.days <= WEEK_GRAIN_MAX_DAYS else "month"
	counts = Counter(bucket(getdate(value), period, grain) for value in created)
	return {
		"grain": grain,
		"total": len(created),
		"previous": _count_applications(period.previous),
		"rows": [{"period": str(start), "count": counts[start]} for start in buckets(period, grain)],
	}


@frappe.whitelist(methods=["GET"])
def get_funnel(from_date: str | None = None, to_date: str | None = None) -> list[dict]:
	"""Of the candidates who applied in the period, how many reached each stock HRMS step.

	Every stage counts the same applicants, so no stage can pass Applied. A later
	step counts whenever it happened, also after the period.
	"""
	_check_read(JOB_APPLICANT, INTERVIEW, JOB_OFFER)
	period = Period.from_args(from_date, to_date)
	cohort = frappe.get_list(
		JOB_APPLICANT, filters=[period.datetime_filter("creation")], pluck="name", order_by=None
	)
	interviews = _rows_for_applicants(
		INTERVIEW,
		["job_applicant", "status"],
		cohort,
		[["status", "!=", INTERVIEW_CANCELLED], NOT_CANCELLED],
	)
	offers = _rows_for_applicants(
		JOB_OFFER, ["job_applicant", "status"], cohort, [["status", "!=", JOB_OFFER_CANCELLED], SUBMITTED]
	)

	stages = (
		("applied", _("Applied"), len(cohort)),
		("interviewed", _("Interviewed"), len({row.job_applicant for row in interviews})),
		(
			"cleared",
			_("Cleared an interview"),
			len({row.job_applicant for row in interviews if row.status == INTERVIEW_CLEARED}),
		),
		("offered", _("Offered"), len({row.job_applicant for row in offers})),
		("hired", _("Hired"), len({row.job_applicant for row in offers if row.status == JOB_OFFER_ACCEPTED})),
	)
	return [{"key": key, "label": label, "count": count} for key, label, count in stages]


@frappe.whitelist(methods=["GET"])
def get_applicant_sources(from_date: str | None = None, to_date: str | None = None) -> dict:
	_check_read(JOB_APPLICANT)
	period = Period.from_args(from_date, to_date)
	counts = count_by(JOB_APPLICANT, "source", [period.datetime_filter("creation")])
	return {"total": sum(counts.values()), "rows": _sorted_rows(counts, "source", "count")}


@frappe.whitelist(methods=["GET"])
def get_hire_sources(from_date: str | None = None, to_date: str | None = None) -> dict:
	"""Hires and applicants per source, for the share and the hire rate.

	- `hires`: offers accepted in the period, for the share of hires.
	- `applicants`: applications created in the period.
	- `hired_applicants`: of those applicants, how many have an accepted offer.
	  The hire rate is `hired_applicants / applicants`, one cohort, so it cannot pass 100%.

	Sources with applicants and no hires are included, so the page can compare
	a source's share of applicants with its share of hires.
	"""
	_check_read(JOB_APPLICANT, JOB_OFFER)
	period = Period.from_args(from_date, to_date)
	hires = Counter(hire.source for hire in _get_hires(period))
	cohort = frappe.get_list(
		JOB_APPLICANT, fields=["name", "source"], filters=[period.datetime_filter("creation")], order_by=None
	)
	applicants = Counter(row.source or None for row in cohort)
	accepted = {
		row.job_applicant
		for row in _rows_for_applicants(
			JOB_OFFER,
			["job_applicant"],
			[row.name for row in cohort],
			[["status", "=", JOB_OFFER_ACCEPTED], SUBMITTED],
		)
	}
	hired_applicants = Counter(row.source or None for row in cohort if row.name in accepted)
	rows = [
		{
			"source": source,
			"hires": hires.get(source, 0),
			"applicants": applicants.get(source, 0),
			"hired_applicants": hired_applicants.get(source, 0),
		}
		for source in set(hires) | set(applicants)
	]
	rows.sort(key=lambda row: (-row["hires"], -row["applicants"]))
	return {"total": sum(hires.values()), "applicants": sum(applicants.values()), "rows": rows}


@frappe.whitelist(methods=["GET"])
def get_hires_by_department(from_date: str | None = None, to_date: str | None = None) -> dict:
	"""Hires per department, ordered by the open positions each department still has.

	At most MAX_DEPARTMENT_ROWS rows. Past that, the rest and the hires with no
	department go into one row with `others` set.
	"""
	_check_read(JOB_APPLICANT, JOB_OFFER, JOB_OPENING)
	period = Period.from_args(from_date, to_date)
	hires = _get_hires(period)
	departments = _job_departments({hire.job_opening for hire in hires})
	counts = Counter(departments.get(hire.job_opening) for hire in hires)
	openings = _open_positions()

	named = sorted(
		(department for department in counts if department),
		key=lambda department: (-openings.get(department, 0), -counts[department]),
	)
	# "Not set" counts as a row of its own, shown as Others.
	groups = len(named) + (None in counts)
	kept = named[: MAX_DEPARTMENT_ROWS - 1] if groups > MAX_DEPARTMENT_ROWS else named

	rows = [
		{"department": name, "hires": counts[name], "open_positions": openings.get(name, 0), "others": False}
		for name in kept
	]
	rest = [department for department in counts if department not in kept]
	if rest:
		rows.append(
			{
				"department": None,
				"hires": sum(counts[department] for department in rest),
				"open_positions": sum(openings.get(department, 0) for department in rest),
				"others": True,
			}
		)
	return {"total": len(hires), "rows": rows}


@frappe.whitelist(methods=["GET"])
def get_hiring_plan(from_date: str | None = None, to_date: str | None = None) -> dict:
	"""Planned (vacancies of jobs posted in the month) against actual hires, per month."""
	_check_read(JOB_APPLICANT, JOB_OFFER, JOB_OPENING)
	period = Period.from_args(from_date, to_date)
	jobs = [
		job
		for filters in posted_filters(
			"between", [f"{period.start} 00:00:00", f"{period.end} 23:59:59.999999"]
		)
		for job in frappe.get_list(
			JOB_OPENING, fields=["posted_on", "creation", "vacancies"], filters=filters, order_by=None
		)
	]
	planned = Counter()
	for job in jobs:
		planned[bucket(getdate(job.posted_on or job.creation), period, "month")] += cint(job.vacancies)
	actual = Counter(bucket(hire.offer_date, period, "month") for hire in _get_hires(period))

	rows = [
		{"month": str(start), "planned": planned[start], "actual": actual[start]}
		for start in buckets(period, "month")
	]
	return {
		"planned": sum(planned.values()),
		"actual": sum(actual.values()),
		"rows": rows,
	}


@frappe.whitelist(methods=["GET"])
def get_time_to_hire(from_date: str | None = None, to_date: str | None = None) -> dict:
	"""Average days to hire per department, and the open positions each department still has."""
	_check_read(JOB_APPLICANT, JOB_OFFER, JOB_OPENING)
	period = Period.from_args(from_date, to_date)
	hires = _get_hires(period)
	departments = _job_departments({hire.job_opening for hire in hires})
	days_by_department = defaultdict(list)
	for hire in hires:
		days_by_department[departments.get(hire.job_opening)].append(hire.days)

	open_positions = _open_positions()

	rows = [
		{
			"department": department,
			"hires": len(days_by_department.get(department, [])),
			"open_positions": open_positions.get(department, 0),
			"avg_days": _mean(days_by_department.get(department, [])),
		}
		for department in set(days_by_department) | set(open_positions)
	]
	rows.sort(key=lambda row: (-row["hires"], -row["open_positions"]))
	return {
		"avg_days": _average_days(hires),
		"previous_avg_days": _average_days(_get_hires(period.previous)),
		"total_days": sum(hire.days for hire in hires),
		"hires": len(hires),
		"rows": rows,
	}


@frappe.whitelist(methods=["GET"])
def get_time_to_fill(
	from_date: str | None = None, to_date: str | None = None, department: str | None = None
) -> dict:
	"""Days each job has been open, at the end of every week of the period, for one department."""
	_check_read(JOB_APPLICANT, JOB_OPENING)
	period = Period.from_args(from_date, to_date)
	jobs = [
		job
		for filters in posted_filters("<=", f"{period.end} 23:59:59.999999")
		for job in frappe.get_list(
			JOB_OPENING,
			fields=["name", "job_title", "department", "posted_on", "creation", "closed_on"],
			filters=filters,
			or_filters=[["status", "=", JOB_OPENING_OPEN], ["closed_on", ">=", period.start]],
			order_by=None,
		)
	]
	job_counts = Counter(job.department for job in jobs if job.department)
	departments = [name for name, _jobs in job_counts.most_common()]
	if department not in job_counts:
		department = departments[0] if departments else None

	ends = week_ends(period)
	series = {
		job.name: [_days_open(job, week_end) for week_end in ends]
		for job in jobs
		if job.department == department
	}
	# The longest-open jobs first: they are the ones to act on.
	shown = sorted(series, key=lambda name: series[name][-1] or 0, reverse=True)[:MAX_TIME_TO_FILL_LINES]
	titles = {job.name: job.job_title for job in jobs}

	rows = []
	for index, week_end in enumerate(ends):
		row = {"week": f"W{index + 1}", "week_end": str(week_end)}
		row.update({name: series[name][index] for name in shown})
		rows.append(row)

	return {
		"departments": departments,
		"department": department,
		"jobs": [{"name": name, "title": titles[name]} for name in shown],
		"rows": rows,
	}


@frappe.whitelist(methods=["GET"])
def get_job_pipeline(
	search: str | None = None, department: str | None = None, limit: int = 5, offset: int = 0
) -> dict:
	"""Open jobs with how many candidates applied, are active, reached each interview type and were hired.

	The interview columns come from the Interview Types used on these jobs, so each site
	gets its own stages.
	"""
	_check_read(JOB_APPLICANT, JOB_OPENING, INTERVIEW)
	open_jobs = _open_jobs_by_posted_date(
		search, department, ["name", "job_title", "department", "location", "vacancies"], newest_first=True
	)
	jobs = _page(open_jobs, limit, offset)
	names = [job.name for job in jobs]
	statuses = _applicant_statuses(names)

	reached = _reached_stages(names)

	rows = []
	for job in jobs:
		counts = statuses.get(job.name, Counter())
		rows.append(
			{
				"name": job.name,
				"title": job.job_title,
				"department": job.department,
				"location": job.location,
				"vacancies": cint(job.vacancies),
				"applied": sum(counts.values()),
				"active": sum(n for status, n in counts.items() if status not in JOB_APPLICANT_CLOSED),
				"hired": counts.get(JOB_APPLICANT_HIRED, 0),
				"stages": {stage: len(applicants) for stage, applicants in reached[job.name].items()},
			}
		)

	return {
		"total": len(open_jobs),
		"stages": _stage_columns(reached),
		"rows": rows,
		"departments": _open_job_departments(),
	}


@frappe.whitelist(methods=["GET"])
def get_job_openings(
	search: str | None = None, department: str | None = None, limit: int = 5, offset: int = 0
) -> dict:
	"""Open jobs with filled positions and days open."""
	_check_read(JOB_APPLICANT, JOB_OPENING)
	# TODO: return priority, recruiter and hiring manager once Job Opening has those
	# fields. Read them behind `frappe.get_meta(JOB_OPENING).has_field(...)`.
	open_jobs = _open_jobs_by_posted_date(
		search, department, ["name", "job_title", "department", "vacancies"]
	)
	jobs = _page(open_jobs, limit, offset)
	statuses = _applicant_statuses([job.name for job in jobs])
	current = getdate(today())

	rows = [
		{
			"name": job.name,
			"title": job.job_title,
			"department": job.department,
			"vacancies": cint(job.vacancies),
			"filled": statuses.get(job.name, Counter()).get(JOB_APPLICANT_HIRED, 0),
			"days_open": (current - getdate(_posted_on(job))).days,
		}
		for job in jobs
	]

	return {
		"total": len(open_jobs),
		"rows": rows,
		"departments": _open_job_departments(),
	}


def _get_hires(period: Period) -> list[frappe._dict]:
	"""Accepted offers dated in the period, with the application behind each one."""
	offers = frappe.get_list(
		JOB_OFFER,
		fields=["job_applicant", "offer_date"],
		filters=[["status", "=", JOB_OFFER_ACCEPTED], period.date_filter("offer_date"), SUBMITTED],
		order_by=None,
	)
	applicants = (
		{
			row.name: row
			for row in frappe.get_list(
				JOB_APPLICANT,
				fields=["name", "creation", "source", "job_title"],
				filters=[["name", "in", list({offer.job_applicant for offer in offers})]],
				order_by=None,
			)
		}
		if offers
		else {}
	)

	hires = []
	for offer in offers:
		applicant = applicants.get(offer.job_applicant)
		if not applicant:
			# The user cannot read this application.
			continue
		offer_date, applied_on = getdate(offer.offer_date), getdate(applicant.creation)
		hires.append(
			frappe._dict(
				offer_date=offer_date,
				source=applicant.source or None,
				job_opening=applicant.job_title,
				days=max((offer_date - applied_on).days, 0),
			)
		)
	return hires


def _count_applications(period: Period) -> int:
	return count(JOB_APPLICANT, [period.datetime_filter("creation")])


def _count_open_jobs(day: date) -> int:
	"""Jobs posted on or before the day and not yet closed on it."""
	return sum(
		count(JOB_OPENING, filters, or_filters=[["status", "=", JOB_OPENING_OPEN], ["closed_on", ">", day]])
		for filters in posted_filters("<=", f"{day} 23:59:59.999999")
	)


def _acceptance_rate(period: Period) -> float | None:
	"""Accepted offers as a share of the offers that got an answer."""
	counts = count_by(
		JOB_OFFER,
		"status",
		[
			["status", "in", [JOB_OFFER_ACCEPTED, JOB_OFFER_REJECTED]],
			period.date_filter("offer_date"),
			SUBMITTED,
		],
	)
	answered = sum(counts.values())
	return round(100 * counts.get(JOB_OFFER_ACCEPTED, 0) / answered, 1) if answered else None


def _applicant_statuses(job_names: list[str]) -> dict[str, Counter]:
	if not job_names:
		return {}
	statuses = defaultdict(Counter)
	for row in frappe.get_list(
		JOB_APPLICANT,
		fields=["job_title", "status", COUNT],
		filters=[["job_title", "in", job_names]],
		group_by="job_title, status",
		order_by=None,
	):
		statuses[row.job_title][row.status] = row.count
	return statuses


def _interviews_for_jobs(job_names: list[str]) -> list[frappe._dict]:
	if not job_names:
		return []
	return frappe.get_list(
		INTERVIEW,
		fields=["job_opening", "interview_type", "job_applicant"],
		filters=[["job_opening", "in", job_names], ["status", "!=", INTERVIEW_CANCELLED], NOT_CANCELLED],
		order_by=None,
	)


def _reached_stages(job_names: list[str]) -> dict[str, dict[str, set]]:
	"""Per job, the applicants who had an interview of each type. Types past the
	most used MAX_PIPELINE_STAGES go into one "Other interviews" stage."""
	by_type = defaultdict(lambda: defaultdict(set))
	for row in _interviews_for_jobs(job_names):
		by_type[row.job_opening][row.interview_type or None].add(row.job_applicant)

	totals = Counter()
	for types in by_type.values():
		for interview_type, applicants in types.items():
			totals[interview_type] += len(applicants)
	# More candidates reach the early rounds, so the count orders the columns.
	kept = set([name for name, _total in totals.most_common() if name][:MAX_PIPELINE_STAGES])

	reached = defaultdict(lambda: defaultdict(set))
	for job, types in by_type.items():
		for interview_type, applicants in types.items():
			stage = interview_type if interview_type in kept else _("Other interviews")
			reached[job][stage] |= applicants
	return reached


def _stage_columns(reached: dict[str, dict[str, set]]) -> list[str]:
	totals = Counter()
	for stages in reached.values():
		for stage, applicants in stages.items():
			totals[stage] += len(applicants)
	other = _("Other interviews")
	columns = [stage for stage, _total in totals.most_common() if stage != other]
	return [*columns, other] if other in totals else columns


def _job_departments(job_names: set[str | None]) -> dict[str, str | None]:
	names = [name for name in job_names if name]
	if not names:
		return {}
	return {
		row.name: row.department or None
		for row in frappe.get_list(
			JOB_OPENING, fields=["name", "department"], filters=[["name", "in", names]], order_by=None
		)
	}


def _open_positions() -> Counter:
	"""Vacancies of the open jobs posted by now, per department. A job posted in the
	future is not an open position yet."""
	positions = Counter()
	for filters in posted_filters("<=", now_datetime()):
		for job in frappe.get_list(
			JOB_OPENING,
			fields=["department", "vacancies"],
			filters=[["status", "=", JOB_OPENING_OPEN], *filters],
			order_by=None,
		):
			if cint(job.vacancies):
				positions[job.department or None] += cint(job.vacancies)
	return positions


def _open_jobs_by_posted_date(
	search: str | None, department: str | None, fields: list[str], newest_first: bool = False
) -> list[frappe._dict]:
	"""Every open job that matches, sorted by its posted date (Posted On, or the created
	date when it is empty). Sorted here because a list query can sort by one column only.
	Open jobs are few, so all of them are read and the page is cut in Python."""
	jobs = frappe.get_list(
		JOB_OPENING,
		fields=[*fields, "posted_on", "creation"],
		filters=_open_job_filters(search, department),
		order_by=None,
	)
	jobs.sort(key=lambda job: (_posted_on(job), job.name), reverse=newest_first)
	return jobs


def _page(rows: list, limit, offset) -> list:
	start = max(cint(offset), 0)
	return rows[start : start + _page_size(limit)]


def _posted_on(job: frappe._dict):
	return job.posted_on or job.creation


def _rows_for_applicants(doctype: str, fields: list[str], applicants: list[str], filters: list) -> list:
	"""Rows of `doctype` for these applicants, in chunks of IN_FILTER_CHUNK names."""
	rows = []
	for start in range(0, len(applicants), IN_FILTER_CHUNK):
		chunk = applicants[start : start + IN_FILTER_CHUNK]
		rows += frappe.get_list(
			doctype, fields=fields, filters=[["job_applicant", "in", chunk], *filters], order_by=None
		)
	return rows


def _open_job_filters(search: str | None, department: str | None) -> list:
	filters = [["status", "=", JOB_OPENING_OPEN]]
	if search and search.strip():
		filters.append(["job_title", "like", f"%{search.strip()}%"])
	if department:
		filters.append(["department", "=", department])
	return filters


def _open_job_departments() -> list[str]:
	"""Departments that have an open job, for the table filters."""
	return sorted(
		name
		for name in frappe.get_list(
			JOB_OPENING,
			filters=[["status", "=", JOB_OPENING_OPEN], ["department", "is", "set"]],
			pluck="department",
			distinct=True,
			order_by=None,
		)
		if name
	)


def _sorted_rows(counts: dict, key: str, value: str) -> list[dict]:
	return [{key: name, value: count} for name, count in sorted(counts.items(), key=lambda item: -item[1])]


def _metric(value, previous) -> dict:
	return {"value": value, "previous": previous}


def _average_days(hires: list[frappe._dict]) -> float | None:
	return _mean([hire.days for hire in hires])


def _mean(values: list[int]) -> float | None:
	return round(sum(values) / len(values), 1) if values else None


def _days_open(job: frappe._dict, day: date) -> int | None:
	posted_on = getdate(_posted_on(job))
	if posted_on > day:
		return None
	closed_on = getdate(job.closed_on) if job.closed_on else None
	return ((closed_on if closed_on and closed_on < day else day) - posted_on).days


def _page_size(limit) -> int:
	return min(max(cint(limit), 1), MAX_TABLE_ROWS)


def _check_read(*doctypes: str) -> None:
	for doctype in doctypes:
		frappe.has_permission(doctype, "read", throw=True)
