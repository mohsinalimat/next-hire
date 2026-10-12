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
  INTERVIEW: "Interview",
  INTERVIEW_FEEDBACK: "Interview Feedback",
  LEAVE_APPLICATION: "Leave Application",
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
