from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta

import frappe
from frappe import _
from frappe.utils import add_months, cint, getdate, today

from next_hire.constants import (
	DOCSTATUS_CANCELLED,
	DOCSTATUS_SUBMITTED,
	JOB_APPLICANT,
	JOB_APPLICANT_CLOSED,
	USER,
)

DEFAULT_PERIOD_DAYS = 30
MAX_PERIOD_DAYS = 366
MAX_PAGE_ROWS = 100

# A `frappe.get_list` field that counts rows. It keeps the doctype permissions.
COUNT = {"COUNT": "*", "as": "count"}
NOT_CANCELLED = ["docstatus", "!=", DOCSTATUS_CANCELLED]
SUBMITTED = ["docstatus", "=", DOCSTATUS_SUBMITTED]


@dataclass(frozen=True)
class Period:
	start: date
	end: date

	@classmethod
	def from_args(cls, from_date: str | None = None, to_date: str | None = None) -> "Period":
		end = getdate(to_date or today())
		start = getdate(from_date) if from_date else end - timedelta(days=DEFAULT_PERIOD_DAYS - 1)
		if start > end:
			frappe.throw(_("The start date must be on or before the end date"))
		if (end - start).days >= MAX_PERIOD_DAYS:
			frappe.throw(_("The date range can be at most {0} days").format(MAX_PERIOD_DAYS))
		return cls(start, end)

	@property
	def days(self) -> int:
		return (self.end - self.start).days + 1

	@property
	def previous(self) -> "Period":
		"""The period of the same length just before this one, for the change figures."""
		end = self.start - timedelta(days=1)
		return Period(end - timedelta(days=self.days - 1), end)

	def date_filter(self, field: str) -> list:
		return [field, "between", [self.start, self.end]]

	def datetime_filter(self, field: str) -> list:
		return [field, "between", [f"{self.start} 00:00:00", f"{self.end} 23:59:59.999999"]]


def count(doctype: str, filters: list, or_filters: list | None = None) -> int:
	rows = frappe.get_list(doctype, fields=[COUNT], filters=filters, or_filters=or_filters, order_by=None)
	return cint(rows[0].count) if rows else 0


def count_by(doctype: str, field: str, filters: list) -> dict:
	rows = frappe.get_list(doctype, fields=[field, COUNT], filters=filters, group_by=field, order_by=None)
	# Empty and unset values are one bucket.
	counts = Counter()
	for row in rows:
		counts[row[field] or None] += cint(row.count)
	return dict(counts)


def posted_filters(operator: str, value) -> list[list]:
	"""Filters for "posted <operator> value", where posted is Posted On, or the created
	date when Posted On is empty. Two filter sets, one query each.

	Frappe compares an empty Posted On as the earliest possible date, so a single
	filter would treat a job with no Posted On as posted long ago.
	"""
	return [
		[["posted_on", "is", "set"], ["posted_on", operator, value]],
		[["posted_on", "is", "not set"], ["creation", operator, value]],
	]


def bucket(day: date, period: Period, grain: str) -> date:
	if grain == "week":
		return period.start + timedelta(days=7 * ((day - period.start).days // 7))
	return day.replace(day=1)


def buckets(period: Period, grain: str) -> list[date]:
	if grain == "week":
		return [period.start + timedelta(days=7 * week) for week in range((period.days + 6) // 7)]
	months, month = [], period.start.replace(day=1)
	while month <= period.end:
		months.append(month)
		month = getdate(add_months(month, 1))
	return months


def week_ends(period: Period) -> list[date]:
	return [min(start + timedelta(days=6), period.end) for start in buckets(period, "week")]


def check_read(*doctypes: str) -> None:
	for doctype in doctypes:
		frappe.has_permission(doctype, "read", throw=True)


def page_size(limit, maximum: int = MAX_PAGE_ROWS) -> int:
	return min(max(cint(limit), 1), maximum)


def posted_on(job: frappe._dict):
	"""The posted date of a job: Posted On, or the created date when it is empty."""
	return job.posted_on or job.creation


def applicant_statuses(job_names: list[str]) -> dict[str, Counter]:
	"""Applicants per job and status, in one grouped query."""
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


def applicant_status_options() -> list[str]:
	"""Job Applicant statuses in the order of the field options. A status that a site
	adds is included, so lists and boards follow the site."""
	options = frappe.get_meta(JOB_APPLICANT).get_options("status") or ""
	return [option for option in options.split("\n") if option]


def active_statuses() -> list[str]:
	"""Statuses of a candidate still in the process: every status except Accepted and Rejected."""
	return [status for status in applicant_status_options() if status not in JOB_APPLICANT_CLOSED]


def user_info(users) -> dict[str, dict]:
	"""Full name and image of each user, for avatars.

	Reads User without the doctype permissions: Desk shows the name and image of
	any user to every desk user, and this returns nothing more.
	"""
	names = sorted({user for user in users if user})
	if not names:
		return {}
	return {
		row.name: {"user": row.name, "full_name": row.full_name or row.name, "image": row.user_image}
		for row in frappe.get_all(
			USER, fields=["name", "full_name", "user_image"], filters={"name": ["in", names]}
		)
	}
