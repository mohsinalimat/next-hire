GUEST = "Guest"

APP_ROUTE = "/next-hire"
LOGIN_ROUTE = "/login"

# HTTP status for the guest redirect. Not 301: Frappe 16 lets the browser cache
# a 301, which would keep sending a signed-in user to the login page.
REDIRECT_STATUS = 302

USER = "User"
HAS_ROLE = "Has Role"
TODO = "ToDo"
JOB_OPENING = "Job Opening"
JOB_APPLICANT = "Job Applicant"
JOB_OFFER = "Job Offer"
INTERVIEW = "Interview"
INTERVIEW_FEEDBACK = "Interview Feedback"
INTERVIEW_DETAIL = "Interview Detail"
LEAVE_APPLICATION = "Leave Application"
EMPLOYEE = "Employee"
SKILL_ASSESSMENT = "Skill Assessment"
COMMUNICATION = "Communication"
COMMENT = "Comment"
FILE = "File"
VERSION = "Version"
EVENT = "Event"
EVENT_PARTICIPANTS = "Event Participants"
EMAIL_TEMPLATE = "Email Template"
HR_SETTINGS = "HR Settings"
STAFFING_PLAN = "Staffing Plan"
STAFFING_PLAN_DETAIL = "Staffing Plan Detail"
DESIGNATION = "Designation"
DESIGNATION_SKILL = "Designation Skill"
SKILL = "Skill"
BRANCH = "Branch"
INTERVIEW_TYPE = "Interview Type"
# The panel table of an Interview Type (a child doctype, not the Interviewer role).
INTERVIEW_TYPE_PANEL = "Interviewer"

# Next Hire's own doctypes.
NEXT_HIRE_SETTINGS = "Next Hire Settings"
INTERVIEW_STAGE = "Interview Stage"
JOB_OPENING_STAGE = "Job Opening Stage"
APPLICATION_FORM_FIELD = "Application Form Field"
STAGE_LOG = "Stage Log"
RECRUITMENT_FUNNEL = "Recruitment Funnel"
INTERVIEW_PIPELINE_TEMPLATE = "Interview Pipeline Template"
INTERVIEW_QUESTION = "Interview Question"
INTERVIEW_TYPE_QUESTION = "Interview Type Question"

APP_DOCTYPES = (
	JOB_OPENING,
	JOB_APPLICANT,
	JOB_OFFER,
	EMPLOYEE,
	INTERVIEW,
	INTERVIEW_FEEDBACK,
	TODO,
	LEAVE_APPLICATION,
	NEXT_HIRE_SETTINGS,
	STAFFING_PLAN,
	BRANCH,
	SKILL,
	DESIGNATION,
	INTERVIEW_TYPE,
	INTERVIEW_PIPELINE_TEMPLATE,
	INTERVIEW_QUESTION,
	EMAIL_TEMPLATE,
)

# Stock HRMS recruitment doctypes. A ToDo linked to one of these is a hiring task.
HIRING_DOCTYPES = (
	STAFFING_PLAN,
	"Job Requisition",
	JOB_OPENING,
	JOB_APPLICANT,
	"Employee Referral",
	INTERVIEW,
	INTERVIEW_FEEDBACK,
	JOB_OFFER,
	"Appointment Letter",
)

SYSTEM_USER = "System User"

ENTRY_DOCTYPES = (JOB_APPLICANT, INTERVIEW)

# Stock HRMS status values the Dashboard counts.
JOB_OPENING_OPEN = "Open"
JOB_OPENING_CLOSED = "Closed"
JOB_OFFER_AWAITING = "Awaiting Response"
JOB_OFFER_ACCEPTED = "Accepted"
JOB_OFFER_REJECTED = "Rejected"
JOB_OFFER_CANCELLED = "Cancelled"
INTERVIEW_CLEARED = "Cleared"
INTERVIEW_CANCELLED = "Cancelled"
# An interview in these states still waits for a decision.
INTERVIEW_UNDECIDED = ("Pending", "Under Review")
JOB_APPLICANT_OPEN = "Open"
# HRMS sets the applicant to the offer status when the offer is accepted or rejected.
JOB_APPLICANT_HIRED = "Accepted"
JOB_APPLICANT_REJECTED = "Rejected"
JOB_APPLICANT_CLOSED = ("Accepted", "Rejected")
TODO_OPEN = "Open"
LEAVE_APPROVED = "Approved"
DOCSTATUS_SUBMITTED = 1
DOCSTATUS_CANCELLED = 2
EVENT_ATTENDING = "Yes"
# Job Opening priority that shows the Urgent badge.
PRIORITY_URGENT = "Urgent"
# Job Opening custom_nh_job_type values. A site can add its own (careers adds Campus).
JOB_TYPES = ("Public", "Private")
JOB_TYPE_DEFAULT = "Public"
# Next Hire Settings stage_email_mode values.
STAGE_EMAIL_ASK = "Ask before sending"
STAGE_EMAIL_AUTO = "Send automatically"
