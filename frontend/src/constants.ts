export const APP_ROUTE = "/next-hire";
export const LOGIN_ROUTE = "/login";
export const DESK_ROUTE = "/desk";
export const GUEST = "Guest";

export const LOGO_PATH = "images/logo.svg";

export const DocType = {
  TODO: "ToDo",
  JOB_OPENING: "Job Opening",
  JOB_APPLICANT: "Job Applicant",
  JOB_OFFER: "Job Offer",
  EMPLOYEE: "Employee",
  INTERVIEW: "Interview",
  INTERVIEW_FEEDBACK: "Interview Feedback",
  LEAVE_APPLICATION: "Leave Application",
  NEXT_HIRE_SETTINGS: "Next Hire Settings",
  STAFFING_PLAN: "Staffing Plan",
  STAFFING_PLAN_DETAIL: "Staffing Plan Detail",
  BRANCH: "Branch",
  SKILL: "Skill",
  DESIGNATION: "Designation",
  INTERVIEW_TYPE: "Interview Type",
  INTERVIEW_PIPELINE_TEMPLATE: "Interview Pipeline Template",
  INTERVIEW_QUESTION: "Interview Question",
  EMAIL_TEMPLATE: "Email Template",
} as const;

export type DocTypeName = typeof DocType[keyof typeof DocType];

export const JobApplicantStatus = {
  OPEN: "Open",
  REPLIED: "Replied",
  SHORTLISTED: "Shortlisted",
  HOLD: "Hold",
  ACCEPTED: "Accepted",
  REJECTED: "Rejected",
} as const;

export const JobOpeningStatus = {
  OPEN: "Open",
  CLOSED: "Closed",
} as const;

export const JobOfferStatus = {
  AWAITING_RESPONSE: "Awaiting Response",
  ACCEPTED: "Accepted",
  REJECTED: "Rejected",
  CANCELLED: "Cancelled",
} as const;

export const InterviewStatus = {
  PENDING: "Pending",
  UNDER_REVIEW: "Under Review",
  CLEARED: "Cleared",
  REJECTED: "Rejected",
} as const;

export const TodoStatus = {
  OPEN: "Open",
  CLOSED: "Closed",
} as const;

/** A job's state is the stock Job Opening status. */
export const JobState = {
  OPEN: "open",
  CLOSED: "closed",
} as const;

export type JobStateName = typeof JobState[keyof typeof JobState];

/** Read only to fill the Source filter. Not an app doctype. */
export const JOB_APPLICANT_SOURCE = "Job Applicant Source";

/** Not app doctypes: read by the Settings dialog through its own API. */
export const INTERVIEW_STAGE = "Interview Stage";
export const INTERVIEW_TYPE = "Interview Type";
export const INTERVIEW_PIPELINE_TEMPLATE = "Interview Pipeline Template";
/** The child table of a job's stages and of a pipeline template's. */
export const JOB_OPENING_STAGE = "Job Opening Stage";
export const EMAIL_TEMPLATE = "Email Template";

/** Not app doctypes: the link fields of the job form search them. */
export const LinkDocType = {
  DESIGNATION: "Designation",
  DEPARTMENT: "Department",
  BRANCH: "Branch",
  EMPLOYMENT_TYPE: "Employment Type",
  USER: "User",
  CURRENCY: "Currency",
  COMPANY: "Company",
  ROLE: "Role",
} as const;

/** The Job Opening priority that shows the Urgent badge. */
export const PRIORITY_URGENT = "Urgent";

/** Next Hire Settings stage_email_mode values. */
export const StageEmailMode = {
  ASK: "Ask before sending",
  AUTO: "Send automatically",
} as const;
