"""Jobs page endpoints. The Home jobs card uses `get_jobs` too.

A job's state is the stock Job Opening status: Open or Closed.
"""

from collections import Counter, defaultdict
from datetime import timedelta

import frappe
from frappe import _
from frappe.query_builder import Case, CustomFunction, Order
from frappe.query_builder import functions as fn
from frappe.utils import cint, getdate, today
from frappe.utils.html_utils import sanitize_html

from next_hire.constants import (
	APPLICATION_FORM_FIELD,
	EMPLOYEE,
	EMPLOYEE_ACTIVE,
	INTERVIEW,
	INTERVIEW_CANCELLED,
	INTERVIEW_PIPELINE_TEMPLATE,
	INTERVIEW_UNDECIDED,
	JOB_APPLICANT,
	JOB_APPLICANT_CLOSED,
	JOB_APPLICANT_HIRED,
	JOB_OFFER,
	JOB_OFFER_AWAITING,
	JOB_OFFER_CANCELLED,
	JOB_OPENING,
	JOB_OPENING_CLOSED,
	JOB_OPENING_OPEN,
	JOB_OPENING_STAGE,
)
from next_hire.pipeline import STAGE_COLUMNS, split_emails
from next_hire.settings import careers_job_url, fresh_since, get_settings
from next_hire.utils import (
	COUNT,
	MAX_LIST_ROWS,
	NOT_CANCELLED,
	SUBMITTED,
	active_statuses,
	applicant_statuses,
	check_read,
	count,
	field_filters,
	in_open_jobs,
	list_count,
	page_size,
	paged,
	posted_on,
	user_info,
)

# Filters for each state.
STATES = {
	"open": [["status", "=", JOB_OPENING_OPEN]],
	"closed": [["status", "=", JOB_OPENING_CLOSED]],
}
# The statuses a bulk action can set, by state.
STATE_STATUS = {"open": JOB_OPENING_OPEN, "closed": JOB_OPENING_CLOSED}
SORTS = ("days_open", "newest", "title", "openings", "priority", "last_updated")
ORDERS = {"asc": Order.asc, "desc": Order.desc}
# Priority sorts by rank, not by name. A job without a priority ranks lowest.
PRIORITY_RANK = {"Low": 1, "Medium": 2, "High": 3, "Urgent": 4}
# Jobs one bulk action can change.
MAX_BULK_JOBS = 100
# Job Opening fields the Filter menu leaves out. None: the menu filters every field,
# as in Desk, next to the page's own status, search and department.
SKIPPED_FILTER_FIELDS = ()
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
	"department",
	"location",
	"employment_type",
	"vacancies",
	"posted_on",
	"creation",
	"closed_on",
	"modified",
	"custom_nh_priority",
	"custom_nh_hiring_manager",
	"custom_nh_work_mode",
	"custom_nh_job_type",
]


@frappe.whitelist(methods=["GET"])
def get_summary() -> dict:
	"""Jobs per state for the tabs, and the openings of open jobs. It reads Job Opening
	only, so it is fast. The candidate numbers of the subtitle are in `get_candidate_totals`."""
	check_read(JOB_OPENING)
	tabs = Counter()
	for row in frappe.get_list(JOB_OPENING, fields=["status", COUNT], group_by="status", order_by=None):
		tabs["all"] += row.count
		tabs[_state(row)] += row.count

	vacancies = frappe.get_list(JOB_OPENING, fields=["vacancies"], filters=STATES["open"], order_by=None)
	return {
		"tabs": {state: tabs.get(state, 0) for state in ("all", *STATES)},
		"openings": sum(cint(job.vacancies) for job in vacancies),
	}


@frappe.whitelist(methods=["GET"])
def get_candidate_totals() -> dict:
	"""Filled and active candidates of all open jobs, for the page subtitle.

	It counts applicants, so it is the slow part of the subtitle. The page asks for it
	after the jobs list has loaded. The numbers are None when the user cannot read Job
	Applicant.
	"""
	check_read(JOB_OPENING)
	if not frappe.has_permission(JOB_APPLICANT, "read"):
		return {"filled": None, "active": None}
	counts = Counter(
		{
			row.status: cint(row.count)
			for row in frappe.get_list(
				JOB_APPLICANT,
				fields=["status", COUNT],
				filters=[in_open_jobs(JOB_APPLICANT)],
				group_by="status",
				order_by=None,
			)
		}
	)
	return {"filled": counts.get(JOB_APPLICANT_HIRED, 0), "active": _active(counts)}


@frappe.whitelist(methods=["GET"])
def get_jobs(
	state: str | None = None,
	search: str | None = None,
	department: str | None = None,
	conditions: str | list | None = None,
	sort: str = "last_updated",
	order: str = "desc",
	limit: int = 20,
	offset: int = 0,
) -> dict:
	"""One page of jobs with their candidates per status.

	The candidate numbers are None when the user cannot read the doctype they count:
	Job Applicant (status counts, filled, new, last activity), Interview and Job Offer.
	"""
	check_read(JOB_OPENING)
	if sort not in SORTS:
		frappe.throw(_("Unknown sort: {0}").format(sort))
	if order not in ORDERS:
		frappe.throw(_("Unknown order: {0}").format(order))

	filters = _filters(state, search, department, conditions)
	current = getdate(today())
	limit = page_size(limit, MAX_LIST_ROWS)
	# One row more than the page tells whether a next page exists, without a COUNT.
	page = _page(filters, sort, ORDERS[order], current, limit + 1, max(cint(offset), 0))
	page = paged(page, limit)
	for job in page["rows"]:
		job.days_open = _days_open(job, current)
	return {
		**page,
		"statuses": active_statuses(),
		"departments": _departments(),
		"rows": _rows(page["rows"], current),
	}


@frappe.whitelist(methods=["GET"])
def get_jobs_count(
	state: str | None = None,
	search: str | None = None,
	department: str | None = None,
	conditions: str | list | None = None,
	exact: bool = False,
) -> dict:
	"""The number of jobs that `get_jobs` lists with the same filters. See `list_count`."""
	check_read(JOB_OPENING)
	return list_count(JOB_OPENING, _filters(state, search, department, conditions), exact=exact)


@frappe.whitelist(methods=["POST"])
def set_state(names: str | list, state: str) -> dict:
	"""Open or close several jobs, for the bulk action on the Jobs page.

	Each job is saved as a document, so its write permission, validation and hooks
	apply. A job that fails is reported and the others are still saved.
	"""
	if state not in STATE_STATUS:
		frappe.throw(_("Unknown job state: {0}").format(state))
	names = frappe.parse_json(names) if isinstance(names, str) else names
	names = list(dict.fromkeys(names or []))
	if len(names) > MAX_BULK_JOBS:
		frappe.throw(_("Change at most {0} jobs at a time").format(MAX_BULK_JOBS))

	status, changed, failed = STATE_STATUS[state], [], []
	for name in names:
		try:
			doc = frappe.get_doc(JOB_OPENING, name)
			if doc.status != status:
				doc.status = status
				doc.save()
			changed.append(name)
		except Exception as error:
			frappe.clear_last_message()
			failed.append({"name": name, "error": str(error) or type(error).__name__})
	return {"changed": changed, "failed": failed}


DETAIL_FIELDS = [
	*JOB_FIELDS,
	"designation",
	"company",
	"closes_on",
	"currency",
	"lower_range",
	"upper_range",
	"salary_per",
	"staffing_plan",
	"planned_vacancies",
	"route",
	"description",
	"custom_nh_summary",
	"custom_nh_benefits",
	"custom_nh_assignment_required",
	"custom_nh_assignment_instructions",
	"custom_nh_assignment_link",
	"custom_nh_assignment_days",
]


@frappe.whitelist(methods=["GET"])
def get_job(name: str) -> dict:
	"""One job for the Job page: its fields and the numbers of its summary strip.

	The candidate numbers are None when the user cannot read the doctype they count.
	"""
	frappe.has_permission(JOB_OPENING, "read", doc=name, throw=True)
	job = frappe.db.get_value(JOB_OPENING, name, DETAIL_FIELDS, as_dict=True)
	if not job:
		frappe.throw(_("Job Opening {0} not found").format(name), frappe.DoesNotExistError)

	current = getdate(today())
	job.days_open = _days_open(job, current)
	return {
		**{
			field: job[field]
			for field in DETAIL_FIELDS
			if field != "modified" and not field.startswith("custom_nh_")
		},
		"work_mode": job.custom_nh_work_mode or None,
		"job_type": job.custom_nh_job_type or None,
		"title": job.job_title,
		"state": _state(job),
		"priority": job.custom_nh_priority or None,
		"hiring_manager": _person(job.custom_nh_hiring_manager),
		"posted_on": posted_on(job),
		"days_open": job.days_open,
		"vacancies": cint(job.vacancies),
		# The page shows the description as HTML, so it is cleaned the same way Frappe
		# cleans user HTML: scripts, event handlers and unsafe links are removed.
		"description": sanitize_html(job.description or "") or None,
		# `summary` is the numbers strip; this is the job's own short text.
		"short_summary": job.custom_nh_summary or None,
		"benefits": sanitize_html(job.custom_nh_benefits or "") or None,
		"assignment": {
			"required": bool(cint(job.custom_nh_assignment_required)),
			"instructions": sanitize_html(job.custom_nh_assignment_instructions or "") or None,
			"link": job.custom_nh_assignment_link or None,
			"days": cint(job.custom_nh_assignment_days) or None,
		},
		"application_form": frappe.get_all(
			APPLICATION_FORM_FIELD,
			fields=["label", "fieldtype", "required"],
			filters={"parent": name, "parenttype": JOB_OPENING, "parentfield": "custom_nh_application_form"},
			order_by="idx asc",
		),
		"summary": _job_summary(name, current),
		"careers": _careers(job),
	}


@frappe.whitelist(methods=["GET"])
def get_referrer(name: str, user: str) -> dict:
	"""The Employee a referral link of job `name` credits for `user`: their active
	Employee, or None. Only its ID, which the link carries anyway."""
	frappe.has_permission(JOB_OPENING, "read", doc=name, throw=True)
	employee = frappe.db.get_value(EMPLOYEE, {"user_id": user, "status": EMPLOYEE_ACTIVE}, "name")
	return {"employee": employee}


def _careers(job: frappe._dict) -> dict | None:
	"""The job's post on the careers site of Next Hire Settings, and what a referral link
	needs: the query parameter and the user's own Employee, the default referrer. None
	when no careers site is set."""
	url = careers_job_url(job.name, job.route)
	if not url:
		return None
	return {
		"url": url,
		"referral_parameter": get_settings().referral_parameter or None,
		"employee": frappe.db.get_value(
			EMPLOYEE, {"user_id": frappe.session.user, "status": EMPLOYEE_ACTIVE}, "name"
		),
	}


# The fields the job form shows, in its order. `custom_nh_stages` is the Stages tab.
FORM_FIELDS = (
	"job_title",
	"status",
	"designation",
	"department",
	"location",
	"custom_nh_work_mode",
	"employment_type",
	"custom_nh_job_type",
	"vacancies",
	"staffing_plan",
	"closes_on",
	"custom_nh_priority",
	"custom_nh_hiring_manager",
	"currency",
	"lower_range",
	"upper_range",
	"salary_per",
	"publish_salary_range",
	"custom_nh_summary",
	"description",
	"custom_nh_benefits",
	"custom_nh_pipeline_template",
	"custom_nh_stages",
	"custom_nh_reminder_email_template",
	"custom_nh_application_form",
	"custom_nh_assignment_required",
	"custom_nh_assignment_instructions",
	"custom_nh_assignment_link",
	"custom_nh_assignment_days",
)
# Rich text fields of the form, cleaned like the description before the page shows them.
HTML_FIELDS = ("description", "custom_nh_benefits", "custom_nh_assignment_instructions")
STAGES_FIELD = "custom_nh_stages"
APPLICATION_FORM = "custom_nh_application_form"
# The columns of an application question the form edits.
QUESTION_FIELDS = (
	"label",
	"fieldtype",
	"required",
	"placeholder",
	"options",
	"description",
	"pattern",
	"link_doctype",
	"applicant_field",
	"read_only",
)

# Child tables the form edits, with their columns.
TABLES = {STAGES_FIELD: STAGE_COLUMNS, APPLICATION_FORM: QUESTION_FIELDS}
# Field types the form can draw for a required field a site adds (for example a required excerpt).
EXTRA_FIELD_TYPES = (
	"Data",
	"Small Text",
	"Text",
	"Long Text",
	"Int",
	"Float",
	"Select",
	"Link",
	"Date",
	"Check",
)
# Fields the form never shows or sets itself: the server or another flow sets them.
# HRMS sets and clears closed_on when the status changes.
SKIPPED_FIELDS = ("company", "route", "posted_on", "closed_on")
# Stock fields a copy starts without: the new job gets its own dates, route and requisition.
NOT_COPIED = (
	"route",
	"posted_on",
	"closes_on",
	"closed_on",
	"job_requisition",
	"staffing_plan",
	"planned_vacancies",
)


@frappe.whitelist(methods=["GET"])
def get_job_form(name: str | None = None, copy_from: str | None = None) -> dict:
	"""The job form: the values of `name`, or of a new job (a copy of `copy_from`, or
	the defaults), with each field's label, options and whether the user may change it.

	A field is read only when the doctype makes it so (vacancies come from the Job
	Requisition) or when the user has no write access to its permission level, as in
	Desk. A hidden field is left out. `extra` lists other required fields of simple
	types that a site adds, so the form can ask for them. `missing_tables` lists the
	required tables the form cannot fill: a new job then has to copy an existing one.
	A copy comes with every table of its source, so it misses none.
	"""
	if name:
		frappe.has_permission(JOB_OPENING, "write", doc=name, throw=True)
		doc = source = frappe.get_doc(JOB_OPENING, name)
	else:
		frappe.has_permission(JOB_OPENING, "create", throw=True)
		doc = source = frappe.new_doc(JOB_OPENING)
		doc.company = frappe.defaults.get_user_default("Company")
		if copy_from:
			frappe.has_permission(JOB_OPENING, "read", doc=copy_from, throw=True)
			source = frappe.get_doc(JOB_OPENING, copy_from)
			doc.company = source.company
	meta = frappe.get_meta(JOB_OPENING)

	fields = {}
	for fieldname in FORM_FIELDS:
		df = meta.get_field(fieldname)
		if df and not df.hidden:
			fields[fieldname] = _field(doc, df)
	extra = [
		{**_field(doc, df), "fieldname": df.fieldname, "fieldtype": df.fieldtype, "doctype": df.options}
		for df in meta.fields
		if df.reqd
		and not df.hidden
		and df.fieldtype in EXTRA_FIELD_TYPES
		and df.fieldname not in FORM_FIELDS
		and df.fieldname not in SKIPPED_FIELDS
	]
	missing_tables = [
		_(df.label)
		for df in meta.fields
		if df.reqd
		and df.fieldtype in ("Table", "Table MultiSelect")
		and df.fieldname not in FORM_FIELDS
		and not source.get(df.fieldname)
	]

	values = {fieldname: source.get(fieldname) for fieldname in fields if fieldname not in TABLES}
	values.update({row["fieldname"]: source.get(row["fieldname"]) for row in extra})
	if not name and "status" in values:
		# A new job starts open, even a copy of a closed one. HR can pick Closed.
		values["status"] = JOB_OPENING_OPEN
	if copy_from and not name:
		# Two openings of a company cannot share a title, so a copy starts without one.
		values["job_title"] = ""
	for fieldname in HTML_FIELDS:
		if fieldname in values:
			values[fieldname] = sanitize_html(values[fieldname] or "")
	for table, columns in TABLES.items():
		if table in fields:
			values[table] = [{column: row.get(column) for column in columns} for row in source.get(table)]
	if not name and not copy_from and STAGES_FIELD in fields and not values[STAGES_FIELD]:
		# A blank job starts from the default pipeline template, as it would on save.
		default = get_settings().default_pipeline_template
		if default and frappe.has_permission(INTERVIEW_PIPELINE_TEMPLATE, "read", doc=default):
			values[STAGES_FIELD] = _template_rows(default)
			if "custom_nh_pipeline_template" in fields:
				values["custom_nh_pipeline_template"] = default
	return {
		"values": values,
		"fields": fields,
		"extra": extra,
		"missing_tables": missing_tables,
		"applicant_fields": _applicant_fields() if APPLICATION_FORM in fields else [],
		"company": doc.company,
		"hiring_manager": _person(source.get("custom_nh_hiring_manager")),
		# The Hiring Manager picker lists only users with this role; None lists everyone.
		"hiring_manager_role": get_settings().hiring_manager_role or None,
	}


@frappe.whitelist(methods=["GET"])
def get_pipeline_template(name: str) -> list[dict]:
	"""The stage rows of a pipeline template, for the job form's Stages tab."""
	frappe.has_permission(INTERVIEW_PIPELINE_TEMPLATE, "read", doc=name, throw=True)
	return _template_rows(name)


def _template_rows(name: str) -> list[dict]:
	from next_hire.next_hire.doctype.interview_pipeline_template.interview_pipeline_template import (
		template_stages,
	)

	return [{column: row.get(column) for column in STAGE_COLUMNS} for row in template_stages(name)]


@frappe.whitelist(methods=["POST"])
def update_job(name: str, values: str | dict) -> None:
	"""Save the job form. The job is saved as a document, so write permission,
	permission levels, validation and the hooks of other apps apply."""
	frappe.has_permission(JOB_OPENING, "write", doc=name, throw=True)
	doc = frappe.get_doc(JOB_OPENING, name)
	_set_values(doc, frappe.parse_json(values))
	doc.save()


@frappe.whitelist(methods=["POST"])
def create_job(values: str | dict, company: str | None = None, copy_from: str | None = None) -> str:
	"""Create a job from the job form and return its name.

	With `copy_from`, the new job starts as a copy of that job, so the fields the form
	does not show (a site's own fields, such as an application form) come along. The
	copy leaves out what each job has of its own: dates, route, requisition and the
	fields the doctype marks No Copy.
	"""
	frappe.has_permission(JOB_OPENING, "create", throw=True)
	if copy_from:
		frappe.has_permission(JOB_OPENING, "read", doc=copy_from, throw=True)
		doc = frappe.copy_doc(frappe.get_doc(JOB_OPENING, copy_from))
		for fieldname in NOT_COPIED:
			doc.set(fieldname, None)
	else:
		doc = frappe.new_doc(JOB_OPENING)
	doc.company = company or doc.company or frappe.defaults.get_user_default("Company")
	# Open unless the form says otherwise: a copy of a closed job must not stay closed.
	doc.status = JOB_OPENING_OPEN
	_set_values(doc, frappe.parse_json(values))
	doc.insert()
	return doc.name


def _field(doc, df) -> dict:
	return {
		"label": _(df.label),
		"reqd": bool(df.reqd),
		"read_only": bool(df.read_only)
		or not doc.has_permlevel_access_to(df.fieldname, df, permission_type="write"),
		"options": [option for option in (df.options or "").split("\n") if option]
		if df.fieldtype == "Select"
		else None,
	}


def _set_values(doc, values: dict) -> None:
	"""Set the form's fields that the user may change. Permission levels are checked
	again by Frappe on save; read-only and hidden fields are never set here."""
	meta = frappe.get_meta(JOB_OPENING)
	allowed = set(FORM_FIELDS) | {
		df.fieldname
		for df in meta.fields
		if df.reqd and df.fieldtype in EXTRA_FIELD_TYPES and df.fieldname not in SKIPPED_FIELDS
	}
	for fieldname, value in values.items():
		df = meta.get_field(fieldname)
		if fieldname not in allowed or not df or df.read_only or df.hidden:
			continue
		if fieldname in TABLES:
			columns = TABLES[fieldname]
			# A row without its first column (the stage, the label) is an empty row.
			rows = [row for row in (value or []) if row.get(columns[0])]
			doc.set(fieldname, [{column: row.get(column) for column in columns} for row in rows])
		elif fieldname in HTML_FIELDS and value:
			doc.set(fieldname, _normal_spaces(value))
		else:
			if fieldname == "staffing_plan" and value != doc.get("staffing_plan"):
				# HRMS keeps the planned openings it found first, and checks the
				# vacancies against them before Next Hire's validation reads the new plan.
				doc.planned_vacancies = None
			doc.set(fieldname, value)


def _normal_spaces(html: str) -> str:
	"""Non-breaking spaces as normal spaces. Text copied from Desk's editor arrives with
	one between every two words; a line cannot break there, so the job post overflows."""
	return html.replace("&nbsp;", " ").replace("\u00a0", " ")


# Field types of Job Applicant that an application answer can be saved to.
ANSWER_FIELD_TYPES = (
	"Data",
	"Small Text",
	"Text",
	"Long Text",
	"Select",
	"Link",
	"Check",
	"Int",
	"Float",
	"Date",
)


def _applicant_fields() -> list[dict]:
	"""Job Applicant fields an application question can save its answer to."""
	return [
		{"fieldname": df.fieldname, "label": _(df.label)}
		for df in frappe.get_meta(JOB_APPLICANT).fields
		if df.fieldtype in ANSWER_FIELD_TYPES and not df.hidden and not df.read_only and df.label
	]


def _job_summary(name: str, current) -> dict:
	"""Active candidates and new this week, candidates in interviews, filled and offers out."""
	summary = {
		"active": None,
		"new": None,
		"filled": None,
		"in_interviews": None,
		"interviews_this_week": None,
		"offers_out": None,
	}
	if frappe.has_permission(JOB_APPLICANT, "read"):
		counts = applicant_statuses([name]).get(name, Counter())
		summary["active"] = _active(counts)
		summary["filled"] = counts.get(JOB_APPLICANT_HIRED, 0)
		summary["new"] = _new_applicants([name], current).get(name, 0)
	if frappe.has_permission(INTERVIEW, "read"):
		undecided = [
			["job_opening", "=", name],
			["status", "in", INTERVIEW_UNDECIDED],
			NOT_CANCELLED,
		]
		summary["in_interviews"] = len(
			set(frappe.get_list(INTERVIEW, filters=undecided, pluck="job_applicant", order_by=None))
		)
		week_end = current + timedelta(days=6)
		summary["interviews_this_week"] = count(
			INTERVIEW, [*undecided, ["scheduled_on", "between", [current, week_end]]]
		)
	if frappe.has_permission(JOB_OFFER, "read"):
		summary["offers_out"] = count(
			JOB_OFFER,
			[
				["job_applicant.job_title", "=", name],
				["status", "=", JOB_OFFER_AWAITING],
				SUBMITTED,
			],
		)
	return summary


def _rows(jobs: list[frappe._dict], current) -> list[dict]:
	names = [job.name for job in jobs]
	can_read_applicants = frappe.has_permission(JOB_APPLICANT, "read")
	statuses = applicant_statuses(names) if can_read_applicants else {}
	new = _new_applicants(names, current) if can_read_applicants else {}
	last = _last_applications(names) if can_read_applicants else {}
	interviewed = _interviewed(names) if frappe.has_permission(INTERVIEW, "read") else None
	offered = _offered(names) if frappe.has_permission(JOB_OFFER, "read") else None
	managers = user_info(job.custom_nh_hiring_manager for job in jobs)
	teams = _hiring_teams(jobs)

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
				"work_mode": job.custom_nh_work_mode or None,
				"employment_type": job.employment_type,
				"vacancies": cint(job.vacancies),
				"days_open": job.days_open,
				"last_activity": activity,
				"applied": sum(counts.values()) if can_read_applicants else None,
				"active": _active(counts) if can_read_applicants else None,
				"filled": counts.get(JOB_APPLICANT_HIRED, 0) if can_read_applicants else None,
				"status_counts": {
					status: n for status, n in counts.items() if status not in JOB_APPLICANT_CLOSED
				}
				if can_read_applicants
				else None,
				"new": new.get(job.name, 0) if can_read_applicants else None,
				"interviewed": len(interviewed.get(job.name, ())) if interviewed is not None else None,
				"offered": offered.get(job.name, 0) if offered is not None else None,
				"priority": job.custom_nh_priority or None,
				"hiring_manager": managers.get(job.custom_nh_hiring_manager),
				"team": teams.get(job.name, []),
			}
		)
	return rows


def _hiring_teams(jobs: list[frappe._dict]) -> dict[str, list[dict]]:
	"""Each job's hiring team: the hiring manager, then the people of its stages
	(`team` on each stage row), each once, with their role ("manager" or "panel").

	The stage teams are on permission level 1, so they are left out for a user who
	cannot read that level. A team address without a User shows as the address.
	"""
	meta = frappe.get_meta(JOB_OPENING)
	stages = meta.get_field(STAGES_FIELD)
	panels: dict[str, list[str]] = defaultdict(list)
	if jobs and stages and stages.permlevel in meta.get_permlevel_access("read"):
		for row in frappe.get_all(
			JOB_OPENING_STAGE,
			fields=["parent", "team"],
			filters={
				"parent": ["in", [job.name for job in jobs]],
				"parenttype": JOB_OPENING,
				"parentfield": STAGES_FIELD,
				"team": ["is", "set"],
			},
			order_by="idx asc",
		):
			panels[row.parent].extend(split_emails(row.team))

	people = user_info(
		[job.custom_nh_hiring_manager for job in jobs] + [e for v in panels.values() for e in v]
	)
	teams = {}
	for job in jobs:
		members, seen = [], set()
		manager = job.custom_nh_hiring_manager
		for user, role in [(manager, "manager")] + [(email, "panel") for email in panels.get(job.name, [])]:
			if not user or user in seen:
				continue
			seen.add(user)
			person = people.get(user) or {"user": user, "full_name": user, "image": None}
			members.append({**person, "role": role})
		teams[job.name] = members
	return teams


def _filters(
	state: str | None, search: str | None, department: str | None, conditions: str | list | None = None
) -> list:
	if state and state not in STATES:
		frappe.throw(_("Unknown job state: {0}").format(state))
	filters = list(STATES[state]) if state else []
	if search and search.strip():
		filters.append(["job_title", "like", f"%{search.strip()}%"])
	if department:
		filters.append(["department", "=", department])
	rows = frappe.parse_json(conditions) if isinstance(conditions, str) else conditions
	return filters + field_filters(JOB_OPENING, rows, SKIPPED_FILTER_FIELDS)


def _page(filters: list, sort: str, order, current, limit: int, offset: int) -> list[frappe._dict]:
	"""One page of jobs, sorted and paged by the database, in `order` (Order.asc or desc).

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
	if sort == "days_open":
		# Open jobs always come first. Closed jobs follow, by the days they were open.
		end = (
			Case()
			.when(job.status == JOB_OPENING_CLOSED, fn.Date(fn.Coalesce(job.closed_on, job.modified)))
			.else_(str(current))
		)
		query = query.orderby(job.status != JOB_OPENING_OPEN)
		key = Greatest(_days_between(fn.Date(posted), end), 0)
	elif sort == "title":
		key = fn.Lower(fn.Coalesce(job.job_title, ""))
	elif sort == "newest":
		key = posted
	elif sort == "openings":
		key = fn.Coalesce(job.vacancies, 0)
	elif sort == "priority":
		rank = Case()
		for priority, value in PRIORITY_RANK.items():
			rank = rank.when(job.custom_nh_priority == priority, value)
		key = rank.else_(0)
	else:
		key = job.modified
	query = query.orderby(key, order=order).orderby(job.name, order=order)
	return query.limit(limit).offset(offset).run(as_dict=True)


def _state(job: frappe._dict) -> str:
	return "closed" if job.status == JOB_OPENING_CLOSED else "open"


def _person(user: str | None) -> dict | None:
	return user_info([user]).get(user) if user else None


def _days_open(job: frappe._dict, current) -> int:
	"""Days from the posted date to today, or to the closed date for a closed job."""
	posted = getdate(posted_on(job))
	end = current
	if job.status == JOB_OPENING_CLOSED:
		end = getdate(job.closed_on or job.modified)
	return max((end - posted).days, 0)


def _active(counts: Counter) -> int:
	return sum(n for status, n in counts.items() if status not in JOB_APPLICANT_CLOSED)


def _new_applicants(job_names: list[str], current=None) -> dict[str, int]:
	"""New applicants per job: those who applied within the New window of Next Hire Settings."""
	since = fresh_since()
	if not job_names or not since:
		return {}
	return {
		row.job_title: cint(row.count)
		for row in frappe.get_list(
			JOB_APPLICANT,
			fields=["job_title", COUNT],
			filters=[["job_title", "in", job_names], ["creation", ">=", since]],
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
