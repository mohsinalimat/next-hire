"""Custom fields and indexes Next Hire adds to HRMS doctypes. The fields use the
`custom_nh_` prefix.

`after_install` and `after_migrate` run `create_custom_fields`, which adds a missing
field and updates a changed one, so a new field reaches every site on its next migrate.
They also run `make_indexes`, which adds a missing index of INDEXES.
"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.custom.doctype.property_setter.property_setter import make_property_setter
from frappe.permissions import add_permission, update_permission_property
from frappe.utils import getdate

from next_hire.constants import (
	APPLICATION_FORM_FIELD,
	DESIGNATION_SKILL,
	EMAIL_TEMPLATE,
	EVENT,
	EVENT_PARTICIPANTS,
	HIRING_MANAGERS_FIELD,
	INTERVIEW,
	INTERVIEW_FEEDBACK,
	INTERVIEW_FEEDBACK_ANSWER,
	INTERVIEW_PIPELINE_TEMPLATE,
	INTERVIEW_STAGE,
	INTERVIEW_TYPE,
	INTERVIEW_TYPE_QUESTION,
	JOB_APPLICANT,
	JOB_HIRING_MANAGER,
	JOB_OFFER,
	JOB_OPENING,
	JOB_OPENING_OPEN,
	JOB_OPENING_STAGE,
	JOB_TYPE_DEFAULT,
	JOB_TYPES,
	MEETING_TYPES,
	NEXT_HIRE_SETTINGS,
	REJECTION_REASON,
	REQUIRED_SKILLS_FIELD,
	VERDICTS,
	VERSION,
)
from next_hire.integrations.frappe_appointment import link_existing_bookings

PRIORITIES = ("Low", "Medium", "High", "Urgent")
WORK_MODES = ("In-Office", "Hybrid", "Remote")

CUSTOM_FIELDS = {
	EVENT: [
		{
			"fieldname": "custom_nh_meeting_type",
			"fieldtype": "Select",
			"label": "Meeting Type",
			"options": "\n" + "\n".join(MEETING_TYPES),
			"insert_after": "location",
			"read_only": 1,
			"hidden": 1,
			"description": "Where an interview happens, as picked in Next Hire's Calendar.",
		},
	],
	JOB_OPENING: [
		{
			"fieldname": "custom_nh_work_mode",
			"fieldtype": "Select",
			"label": "Work Mode",
			"options": "\n" + "\n".join(WORK_MODES),
			"insert_after": "location",
			"in_standard_filter": 1,
			"description": 'Where the work happens. With a Location (Branch) it reads "Pune, India · Hybrid".',
		},
		{
			"fieldname": "custom_nh_job_type",
			"fieldtype": "Select",
			"label": "Job Type",
			"options": "\n".join(JOB_TYPES),
			"default": JOB_TYPE_DEFAULT,
			"insert_after": "employment_type",
			"in_standard_filter": 1,
		},
		{
			"fieldname": "custom_nh_summary",
			"fieldtype": "Small Text",
			"label": "Summary",
			"insert_after": "description",
			"description": "One or two lines for job cards and listings. Optional.",
		},
		{
			"fieldname": "custom_nh_benefits",
			"fieldtype": "Text Editor",
			"label": "Benefits",
			"insert_after": "custom_nh_summary",
			"description": "What the job offers on top of pay, shown on the job post. Optional.",
		},
		{
			"fieldname": "custom_nh_priority",
			"fieldtype": "Select",
			"label": "Priority",
			"options": "\n" + "\n".join(PRIORITIES),
			"insert_after": "status",
			"in_standard_filter": 1,
		},
		{
			"fieldname": "custom_nh_opened_on",
			"fieldtype": "Date",
			"label": "Opened On",
			"insert_after": "custom_nh_priority",
			"read_only": 1,
			"no_copy": 1,
			"description": "When the job last opened: created, or set back to Open. Days open count from here.",
		},
		{
			"fieldname": HIRING_MANAGERS_FIELD,
			"fieldtype": "Table MultiSelect",
			"label": "Hiring Managers",
			"options": JOB_HIRING_MANAGER,
			"insert_after": "custom_nh_priority",
			"description": "The people who own this hire. A job can have more than one.",
		},
		{
			"fieldname": REQUIRED_SKILLS_FIELD,
			"fieldtype": "Table MultiSelect",
			"label": "Required Skills",
			"options": DESIGNATION_SKILL,
			"insert_after": HIRING_MANAGERS_FIELD,
			"description": "What the job asks for. Filled from the designation; add or remove skills for this job only. Candidates are matched against these.",
		},
		{
			"fieldname": "custom_nh_pipeline_tab",
			"fieldtype": "Tab Break",
			"label": "Stages",
			"insert_after": "publish_salary_range",
		},
		{
			"fieldname": "custom_nh_pipeline_template",
			"fieldtype": "Link",
			"label": "Pipeline Template",
			"options": INTERVIEW_PIPELINE_TEMPLATE,
			"insert_after": "custom_nh_pipeline_tab",
			"description": "Picking a template fills the stages from it. The job's stages can be changed after that.",
		},
		{
			"fieldname": "custom_nh_stages",
			"fieldtype": "Table",
			"label": "Stages",
			"options": JOB_OPENING_STAGE,
			"insert_after": "custom_nh_pipeline_template",
			"description": "The stages of this job, in order. A candidate of this job can only be in one of these stages.",
		},
		{
			"fieldname": "custom_nh_reminder_email_template",
			"fieldtype": "Link",
			"label": "Reminder Email Template",
			"options": EMAIL_TEMPLATE,
			"insert_after": "custom_nh_stages",
			"description": "Sent once a day to a stage's team for each candidate past the stage's time limit.",
		},
		{
			"fieldname": "custom_nh_application_tab",
			"fieldtype": "Tab Break",
			"label": "Application Form",
			"insert_after": "custom_nh_reminder_email_template",
		},
		{
			"fieldname": "custom_nh_application_form",
			"fieldtype": "Table",
			"label": "Application Form",
			"options": APPLICATION_FORM_FIELD,
			"insert_after": "custom_nh_application_tab",
			"description": "The questions candidates answer when they apply, in order, on top of the standard ones.",
		},
		{
			"fieldname": "custom_nh_assignment_tab",
			"fieldtype": "Tab Break",
			"label": "Assignment",
			"insert_after": "custom_nh_application_form",
		},
		{
			"fieldname": "custom_nh_assignment_required",
			"fieldtype": "Check",
			"label": "Assignment Required",
			"insert_after": "custom_nh_assignment_tab",
			"description": "Candidates of this job do a take-home assignment.",
		},
		{
			"fieldname": "custom_nh_assignment_instructions",
			"fieldtype": "Text Editor",
			"label": "Assignment Instructions",
			"insert_after": "custom_nh_assignment_required",
			"depends_on": "custom_nh_assignment_required",
		},
		{
			"fieldname": "custom_nh_assignment_link",
			"fieldtype": "Data",
			"options": "URL",
			"label": "Assignment Link",
			"insert_after": "custom_nh_assignment_instructions",
			"depends_on": "custom_nh_assignment_required",
			"description": "Where candidates find or submit the assignment.",
		},
		{
			"fieldname": "custom_nh_assignment_days",
			"fieldtype": "Int",
			"label": "Days to Complete",
			"non_negative": 1,
			"insert_after": "custom_nh_assignment_link",
			"depends_on": "custom_nh_assignment_required",
			"description": "Days a candidate has to send the assignment.",
		},
	],
	INTERVIEW_TYPE: [
		{
			"fieldname": "custom_nh_scheduler_link",
			"fieldtype": "Data",
			"options": "URL",
			"label": "Scheduler Link",
			"insert_after": "designation",
			"description": "The page where candidates book this interview.Stage emails can use {{ interview_type.custom_nh_scheduler_link }}.",
		},
		{
			"fieldname": "custom_nh_questions",
			"fieldtype": "Table",
			"label": "Questions",
			"options": INTERVIEW_TYPE_QUESTION,
			"insert_after": "expected_skill_set",
			"description": "The questions interviewers of this type ask, in order. Each brings its skill.",
		},
	],
	INTERVIEW_FEEDBACK: [
		{
			"fieldname": "custom_nh_recommendation",
			"fieldtype": "Select",
			"label": "Recommendation",
			"options": "\n" + "\n".join(reversed(VERDICTS)),
			"insert_after": "result",
			"description": "Would the interviewer hire the candidate. Sets the Result: a yes is Cleared, a no is Rejected.",
		},
		{
			"fieldname": "custom_nh_answers",
			"fieldtype": "Table",
			"label": "Answers",
			"options": INTERVIEW_FEEDBACK_ANSWER,
			"insert_after": "skill_assessment",
			"description": "The verdict and note per question of the evaluation form. The skill ratings are their averages.",
		},
	],
	JOB_APPLICANT: [
		{
			"fieldname": "custom_nh_stage",
			"fieldtype": "Link",
			"label": "Stage",
			"options": INTERVIEW_STAGE,
			"insert_after": "status",
			"in_standard_filter": 1,
			"search_index": 1,
		},
		{
			"fieldname": "custom_nh_current_title",
			"fieldtype": "Data",
			"label": "Current Title",
			"insert_after": "country",
			"description": "The candidate's job title now, such as Product Manager.",
		},
		{
			"fieldname": "custom_nh_current_company",
			"fieldtype": "Data",
			"label": "Current Company",
			"insert_after": "custom_nh_current_title",
		},
		{
			"fieldname": "custom_nh_previous_application",
			"fieldtype": "Link",
			"label": "Previous Application",
			"options": JOB_APPLICANT,
			"insert_after": "custom_nh_current_company",
			"read_only": 1,
			"no_copy": 1,
			"description": "The application this candidate was added again from, through Add from talent pool.",
		},
		{
			"fieldname": "custom_nh_rejection_reason",
			"fieldtype": "Link",
			"label": "Rejection Reason",
			"options": REJECTION_REASON,
			"insert_after": "status",
			"depends_on": "eval:doc.status == 'Rejected'",
			"description": "Why the candidate was rejected. Only the hiring team sees it.",
			# The talent pool reads the silver medalists by their reason.
			"search_index": 1,
		},
		{
			"fieldname": "custom_nh_stage_since",
			"fieldtype": "Datetime",
			"label": "In Stage Since",
			"insert_after": "custom_nh_stage",
			"read_only": 1,
			"no_copy": 1,
		},
		{
			"fieldname": "custom_nh_utm_section",
			"fieldtype": "Section Break",
			"label": "Campaign",
			"insert_after": "employee_referral",
			"collapsible": 1,
		},
		*[
			{
				"fieldname": f"custom_nh_utm_{part}",
				"fieldtype": "Data",
				"label": f"UTM {part.title()}",
				"insert_after": previous,
				"read_only": 1,
				"no_copy": 1,
			}
			for part, previous in (
				("source", "custom_nh_utm_section"),
				("medium", "custom_nh_utm_source"),
				("campaign", "custom_nh_utm_medium"),
				("term", "custom_nh_utm_campaign"),
				("content", "custom_nh_utm_term"),
			)
		],
		{
			"fieldname": "custom_nh_resume_tab",
			"fieldtype": "Tab Break",
			"label": "Resume Information",
			"insert_after": "upper_range",
		},
		{
			"fieldname": "custom_nh_match_score",
			"fieldtype": "Percent",
			"label": "Match Score",
			"insert_after": "custom_nh_resume_tab",
			"read_only": 1,
			"no_copy": 1,
		},
		{
			"fieldname": "custom_nh_skills",
			"fieldtype": "Small Text",
			"label": "Skills",
			"insert_after": "custom_nh_match_score",
			"read_only": 1,
			"no_copy": 1,
			"description": "Skills found in the resume, one per line.",
		},
		{
			"fieldname": "custom_nh_match_details",
			"fieldtype": "JSON",
			"label": "Match Details",
			"insert_after": "custom_nh_skills",
			"read_only": 1,
			"no_copy": 1,
		},
		{
			"fieldname": "custom_nh_resume_text",
			"fieldtype": "Long Text",
			"label": "Resume Text",
			"insert_after": "custom_nh_match_details",
			"read_only": 1,
			"no_copy": 1,
		},
		{
			"fieldname": "custom_nh_resume_flags",
			"fieldtype": "JSON",
			"label": "Resume Flags",
			"insert_after": "custom_nh_resume_text",
			"read_only": 1,
			"no_copy": 1,
			"description": "Hidden text, invisible characters or instructions aimed at an AI found in the resume or the cover letter. See next_hire/resume_check.py.",
		},
		{
			"fieldname": "custom_nh_assignment_tab",
			"fieldtype": "Tab Break",
			"label": "Assignment",
			"insert_after": "custom_nh_resume_flags",
		},
		{
			"fieldname": "custom_nh_assignment_deadline",
			"fieldtype": "Datetime",
			"label": "Assignment Deadline",
			"insert_after": "custom_nh_assignment_tab",
			"no_copy": 1,
			"description": "Set when the candidate enters the assignment stage of Next Hire Settings: that time plus the job's Days to Complete.",
		},
		{
			"fieldname": "custom_nh_assignment_link",
			"fieldtype": "Small Text",
			"options": "",
			"label": "Assignment Links",
			"insert_after": "custom_nh_assignment_deadline",
			"no_copy": 1,
			"description": "The candidate's work, one per line, as the candidate sent them: a repository, a document, a video or a file.",
		},
		{
			"fieldname": "custom_nh_application_tab",
			"fieldtype": "Tab Break",
			"label": "Application",
			"insert_after": "custom_nh_assignment_link",
		},
		{
			"fieldname": "custom_nh_application_answers",
			"fieldtype": "JSON",
			"label": "Application Answers",
			"insert_after": "custom_nh_application_tab",
			"read_only": 1,
			"no_copy": 1,
			"description": "What the candidate answered on the application form, in order, as a list of question and answer. Only the questions not saved to a Job Applicant field (Application Form Field, applicant_field).",
		},
	],
}


# Job Opening fields that must not reach a public job board. Sites often give Guest
# read on Job Opening, which covers every permission level 0 field. These hold the
# hiring process and staff users, so they are on level 1.
PRIVATE_JOB_FIELDS = (
	"custom_nh_pipeline_template",
	"custom_nh_stages",
	"custom_nh_reminder_email_template",
	HIRING_MANAGERS_FIELD,
)
# Roles that get level 1 on Job Opening, and whether they may write it.
JOB_LEVEL_1_ROLES = {"System Manager": True, "HR Manager": True, "HR User": True, "Interviewer": False}


# Indexes for the filters of Next Hire's pages, on HRMS tables that grow with the
# applicants. Fields HRMS indexes already (Job Applicant job_title) are not repeated.
INDEXES = {
	# Candidates per job and status: the Jobs table, the stage counts and the subtitles.
	# New and last application per job: the Jobs table.
	# The candidate picker matches the start of a name.
	# The talent pool leaves out referrals that already have an application.
	JOB_APPLICANT: [
		("job_title", "status"),
		("job_title", "creation"),
		("applicant_name",),
		("employee_referral",),
	],
	# Next steps, interview counts per job, and the schedule by date.
	INTERVIEW: [("job_applicant",), ("job_opening",), ("scheduled_on",)],
	INTERVIEW_FEEDBACK: [("interview",), ("job_applicant",)],
	JOB_OFFER: [("job_applicant",)],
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


def make_property_setters():
	for doctype, fieldname, prop, value, property_type in PROPERTY_SETTERS:
		make_property_setter(
			doctype, fieldname, prop, value, property_type, validate_fields_for_doctype=False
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
	create_custom_fields(CUSTOM_FIELDS, ignore_validate=True, update=True)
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


for _field in CUSTOM_FIELDS[JOB_OPENING]:
	if _field["fieldname"] in PRIVATE_JOB_FIELDS:
		_field["permlevel"] = 1

# A site can make Job Opening or Job Applicant submittable. Next Hire's fields stay
# editable then, like the stock fields Next Hire changes.
for _fields in CUSTOM_FIELDS.values():
	for _field in _fields:
		_field["allow_on_submit"] = 1
