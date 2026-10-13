GUEST = "Guest"

APP_ROUTE = "/next-hire"
LOGIN_ROUTE = "/login"

# HTTP status for the guest redirect. Not 301: Frappe 16 lets the browser cache
# a 301, which would keep sending a signed-in user to the login page.
REDIRECT_STATUS = 302

USER = "User"
TODO = "ToDo"
JOB_OPENING = "Job Opening"
JOB_APPLICANT = "Job Applicant"
JOB_OFFER = "Job Offer"
INTERVIEW = "Interview"
INTERVIEW_FEEDBACK = "Interview Feedback"
INTERVIEW_DETAIL = "Interview Detail"
LEAVE_APPLICATION = "Leave Application"
EMPLOYEE = "Employee"

APP_DOCTYPES = (
	JOB_OPENING,
	JOB_APPLICANT,
	JOB_OFFER,
	INTERVIEW,
	INTERVIEW_FEEDBACK,
	TODO,
	LEAVE_APPLICATION,
)

# Stock HRMS recruitment doctypes. A ToDo linked to one of these is a hiring task.
HIRING_DOCTYPES = (
	"Staffing Plan",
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
