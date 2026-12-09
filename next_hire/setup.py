"""Custom fields and indexes Next Hire adds to HRMS doctypes. The fields use the
`custom_nh_` prefix and are in `custom_fields.json`.

`after_install` and `after_migrate` run `create_custom_fields`, which adds a missing
field and updates a changed one, so a new field reaches every site on its next migrate.
They also run `make_indexes`, which adds a missing index of INDEXES.
"""

import json

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.custom.doctype.property_setter.property_setter import make_property_setter
from frappe.permissions import add_permission, update_permission_property
from frappe.utils import getdate

from next_hire.constants import (
	DESIGNATION_SKILL,
	EVENT,
	EVENT_PARTICIPANTS,
	HIRING_MANAGERS_FIELD,
	INTERVIEW,
	INTERVIEW_FEEDBACK,
	INTERVIEW_TYPE,
	JOB_APPLICANT,
	JOB_OPENING,
	JOB_OPENING_APPROVED,
	JOB_OPENING_CLOSED,
	JOB_OPENING_DRAFT,
	JOB_OPENING_OPEN,
	NEXT_HIRE_SETTINGS,
	REQUIRED_SKILLS_FIELD,
	VERSION,
)
from next_hire.integrations.frappe_appointment import link_existing_bookings

# Job Opening fields that must not reach a public job board. Sites often give Guest
# read on Job Opening, which covers every permission level 0 field. These hold the
# hiring process and staff users, so they are on level 1.
PRIVATE_JOB_FIELDS = (
	"custom_nh_pipeline_template",
	"custom_nh_stages",
	"custom_nh_reminder_email_template",
	HIRING_MANAGERS_FIELD,
	"custom_nh_decided_by",
	"custom_nh_decided_on",
	"custom_nh_decision_note",
	"custom_nh_submitted_by",
	"custom_nh_submitted_on",
	"custom_nh_submitted_reason",
	"custom_nh_review_reminded_on",
	"custom_nh_review_confirmed_on",
)
# Roles that get level 1 on Job Opening, and whether they may write it.
JOB_LEVEL_1_ROLES = {"System Manager": True, "HR Manager": True, "HR User": True, "Interviewer": False}


# Indexes for the filters of Next Hire's pages, on HRMS tables that grow with the
# applicants. Fields HRMS indexes already (Job Applicant job_title) are not repeated.
INDEXES = {
	# Candidates per job and status: the Jobs table, the stage counts and the subtitles.
	# New and last application per job: the Jobs table and its Last updated sort.
	# The candidate picker matches the start of a name.
	# The talent pool leaves out referrals that already have an application.
	# Other applications of the same email (the Candidate page), and duplicates per job on add.
	JOB_APPLICANT: [
		("email_id", "job_title"),
		("job_title", "status"),
		("job_title", "creation"),
		("applicant_name",),
		("employee_referral",),
	],
	# Next steps, interview counts per job, and the schedule by date.
	INTERVIEW: [("job_applicant",), ("job_opening",), ("scheduled_on",)],
	INTERVIEW_FEEDBACK: [("interview",), ("job_applicant",)],
	# The Calendar finds each interview's Event, and the Events and invites in a range.
	EVENT: [("reference_doctype", "reference_docname"), ("starts_on",)],
	EVENT_PARTICIPANTS: [("email",)],
}


def after_install():
	make_custom_fields()
	make_property_setters()
	make_permissions()
	make_indexes()
	store_settings_defaults()
	# Patches are marked done on install without running: the candidate's emails need this one.
	from next_hire.patches import set_candidate_email_templates

	set_candidate_email_templates.execute()
	# An install marks every patch as done without running it, so the jobs a site
	# already has get their required skills here (the patch does it on existing installs),
	# and the active candidates of the open jobs are matched against them. The rest wait
	# for a change, or for a manual `resume.enqueue_rematch_all`.
	fill_required_skills()
	from next_hire.resume import enqueue_rematch_active

	enqueue_rematch_active()


def after_migrate():
	make_custom_fields()
	make_property_setters()
	make_permissions()
	make_indexes()
	store_settings_defaults()
	link_existing_bookings()
	fill_opened_on()


def fill_required_skills():
	"""Required skills for jobs that have none: their designation's skills. Rows are
	written to the child table directly, since the patch runs before the custom field
	exists. Run once (the patch, `after_install`), not on every migrate: a job whose
	skills HR removed would get them back."""
	from next_hire.matching import designation_skills

	with_skills = set(
		frappe.get_all(
			DESIGNATION_SKILL,
			filters={"parenttype": JOB_OPENING, "parentfield": REQUIRED_SKILLS_FIELD},
			pluck="parent",
			distinct=True,
		)
	)
	skills_of = {}
	for job, designation in frappe.get_all(
		JOB_OPENING, filters={"designation": ("is", "set")}, fields=["name", "designation"], as_list=True
	):
		if job in with_skills:
			continue
		if designation not in skills_of:
			skills_of[designation] = designation_skills(designation)
		for idx, skill in enumerate(skills_of[designation], start=1):
			frappe.get_doc(
				{
					"doctype": DESIGNATION_SKILL,
					"parent": job,
					"parenttype": JOB_OPENING,
					"parentfield": REQUIRED_SKILLS_FIELD,
					"idx": idx,
					"skill": skill,
				}
			).db_insert()


def fill_opened_on():
	"""Opened On for jobs that have none: the last time their status became Open (from
	the Version rows Track Changes keeps), else their posted date, else their created date.
	Runs after each migrate and only fills empty ones."""
	jobs = frappe.get_all(
		JOB_OPENING,
		filters={"custom_nh_opened_on": ["is", "not set"]},
		fields=["name", "posted_on", "creation"],
	)
	if not jobs:
		return
	reopened = {}
	for row in frappe.get_all(
		VERSION,
		filters={
			"ref_doctype": JOB_OPENING,
			"docname": ["in", [job.name for job in jobs]],
			"data": ["like", '%"status"%'],
		},
		fields=["docname", "data", "creation"],
		order_by="creation asc",
	):
		changes = (frappe.parse_json(row.data) or {}).get("changed") or []
		if any(change[0] == "status" and change[2] == JOB_OPENING_OPEN for change in changes):
			reopened[row.docname] = row.creation
	for job in jobs:
		opened = reopened.get(job.name) or job.posted_on or job.creation
		frappe.db.set_value(
			JOB_OPENING, job.name, "custom_nh_opened_on", getdate(opened), update_modified=False
		)


def store_settings_defaults():
	"""Store the default of each Next Hire Settings field that was never saved.

	Frappe keeps a Single's values only once it is saved, so until then a field with a
	default reads empty. A field someone saved, even empty, keeps its value.
	"""
	stored = frappe.db.get_singles_dict(NEXT_HIRE_SETTINGS)
	for field in frappe.get_meta(NEXT_HIRE_SETTINGS).fields:
		if field.default and field.fieldname not in stored:
			frappe.db.set_single_value(NEXT_HIRE_SETTINGS, field.fieldname, field.default)


INTERVIEW_TIME_FIELDS = ("scheduled_on", "from_time", "to_time")

# Stock field properties Next Hire changes: (doctype, field, property, value, type).
PROPERTY_SETTERS = (
	(JOB_OPENING, "salary_per", "options", "Hour\nDay\nWeek\nMonth\nYear", "Text"),
	(
		JOB_OPENING,
		"status",
		"options",
		"\n".join((JOB_OPENING_DRAFT, JOB_OPENING_APPROVED, JOB_OPENING_OPEN, JOB_OPENING_CLOSED)),
		"Text",
	),
	# Draft comes first in the options, and HRMS gives the status no default, so a job made
	# outside Next Hire (Desk, a Job Requisition) would start as Draft even with approval off.
	(JOB_OPENING, "status", "default", JOB_OPENING_OPEN, "Text"),
	# HRMS fills Vacancies only from a Job Requisition and hides it without one. A job
	# without a requisition needs its seats too: the field is editable and always shown,
	# and a requisition still fills it when it is empty.
	(JOB_OPENING, "vacancies", "read_only", "0", "Check"),
	(JOB_OPENING, "vacancies", "depends_on", "", "Data"),
	(JOB_OPENING, "vacancies", "fetch_if_empty", "1", "Check"),
	# HRMS fills the Staffing Plan from the company and designation. The job form lets
	# HR pick another submitted plan of the company; Next Hire checks it (pipeline.py).
	(JOB_OPENING, "staffing_plan", "read_only", "0", "Check"),
	# Source Name is the employee who referred the candidate. Without this, an HR user whose
	# Employee User Permission applies to all doctypes (the HRMS default) cannot open any
	# candidate referred by someone else. Access stays with Job Applicant's own permissions.
	(JOB_APPLICANT, "source_name", "ignore_user_permissions", "1", "Check"),
	# A stage's Interview is made when the candidate enters the stage, before anyone picks
	# a time (or while a booking link waits for the candidate). Every save of it, by Next
	# Hire, Desk, frappe_appointment or an HRMS hook, must work without a date and time.
	*((INTERVIEW, field, "reqd", "0", "Check") for field in INTERVIEW_TIME_FIELDS),
)


# Doctype properties Next Hire changes: (doctype, property, value, type).
DOCTYPE_PROPERTY_SETTERS = (
	# The Job page's timeline shows each change of a job (job approval), and Opened On reads
	# when a job last opened from the same Version rows.
	(JOB_OPENING, "track_changes", "1", "Check"),
)


def make_property_setters():
	for doctype, fieldname, prop, value, property_type in PROPERTY_SETTERS:
		make_property_setter(
			doctype, fieldname, prop, value, property_type, validate_fields_for_doctype=False
		)
	for doctype, prop, value, property_type in DOCTYPE_PROPERTY_SETTERS:
		make_property_setter(
			doctype, None, prop, value, property_type, for_doctype=True, validate_fields_for_doctype=False
		)


def make_indexes():
	"""Adds each index in INDEXES that is missing. A one-field index is also set as the
	field's Search Index (a Property Setter): a schema sync drops an index on a field
	that is not marked so."""
	for doctype, indexes in INDEXES.items():
		for fields in indexes:
			if len(fields) == 1:
				_mark_search_index(doctype, fields[0])
			frappe.db.add_index(doctype, list(fields), "_".join(fields) + "_index")


def _mark_search_index(doctype: str, fieldname: str):
	field = frappe.get_meta(doctype).get_field(fieldname)
	if not field or field.search_index:
		return
	make_property_setter(doctype, fieldname, "search_index", 1, "Check", validate_fields_for_doctype=False)


# Custom fields an earlier version added and no longer uses. Removed on migrate.
REMOVED_FIELDS = {
	JOB_OPENING: ["custom_nh_stage_team", "custom_nh_hiring_manager"],
	JOB_APPLICANT: ["custom_nh_linkedin", "custom_nh_assignment"],
	INTERVIEW_TYPE: ["custom_nh_note_on_no"],
}


def make_custom_fields():
	create_custom_fields(custom_fields(), ignore_validate=True, update=True)
	for doctype, fieldnames in REMOVED_FIELDS.items():
		for fieldname in fieldnames:
			name = frappe.db.get_value("Custom Field", {"dt": doctype, "fieldname": fieldname})
			if name:
				frappe.delete_doc("Custom Field", name, force=True, ignore_permissions=True)


def make_permissions():
	"""Level 1 rules on Job Opening for the roles that work with its private fields.
	Adds a rule only when the role exists and has none yet, so a site's own rules stay."""
	for role, can_write in JOB_LEVEL_1_ROLES.items():
		if not frappe.db.exists("Role", role):
			continue
		if frappe.db.exists("Custom DocPerm", {"parent": JOB_OPENING, "role": role, "permlevel": 1}):
			continue
		add_permission(JOB_OPENING, role, 1)
		if can_write:
			update_permission_property(JOB_OPENING, role, 1, "write", 1)


def custom_fields() -> dict[str, list[dict]]:
	"""The custom fields of `custom_fields.json`, per doctype: every field stays editable
	on submit, and PRIVATE_JOB_FIELDS are on permission level 1."""
	with open(frappe.get_app_path("next_hire", "custom_fields.json")) as file:
		fields = json.load(file)
	for doctype_fields in fields.values():
		for field in doctype_fields:
			# A site can make Job Opening or Job Applicant submittable. Next Hire's fields stay editable then, like the stock fields Next Hire changes.
			field["allow_on_submit"] = 1
	for field in fields[JOB_OPENING]:
		if field["fieldname"] in PRIVATE_JOB_FIELDS:
			field["permlevel"] = 1
	return fields
