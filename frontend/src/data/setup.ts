import { DocType, type DocTypeName } from "../constants";
import type { SortOption } from "./sort";

const API = "next_hire.api.records.";
export const GET_RECORDS = API + "get_records";
export const GET_RECORDS_COUNT = API + "get_records_count";

/** A Setup page: one doctype, listed with Desk's filters, opened in a dialog. */
export type SetupPage = {
  /** The route name and the path under /setup. */
  name: string;
  path: string;
  /** The sidebar section and the page's breadcrumb. */
  section: "Setup" | "Frappe Appointment";
  doctype: DocTypeName;
  /** "Branch", for "New branch". */
  label: string;
  /** "Branches", the sidebar item and the page title. */
  plural: string;
  icon: string;
  /** The line under the title of a new record. */
  description: string;
  /** Interview Types: a column to set up each type's evaluation form. */
  evaluationForm?: boolean;
};

/** The Setup pages, in the sidebar's order. Staffing plans has a page of its own. */
export const SETUP_PAGES: SetupPage[] = [
  {
    name: "Branches",
    path: "branches",
    doctype: DocType.BRANCH,
    label: "Branch",
    plural: "Branches",
    icon: "lucide-map-pin",
    description: "A place a job is located, such as an office.",
    section: "Setup",
  },
  {
    name: "Skills",
    path: "skills",
    doctype: DocType.SKILL,
    label: "Skill",
    plural: "Skills",
    icon: "lucide-sparkles",
    description: "A skill designations ask for and resumes are matched on.",
    section: "Setup",
  },
  {
    name: "Designations",
    path: "designations",
    doctype: DocType.DESIGNATION,
    label: "Designation",
    plural: "Designations",
    icon: "lucide-badge",
    description: "A role a job hires for, with the skills it needs.",
    section: "Setup",
  },
  {
    name: "InterviewTypes",
    path: "interview-types",
    doctype: DocType.INTERVIEW_TYPE,
    label: "Interview type",
    plural: "Interview types",
    icon: "lucide-users",
    description: "An interview round, with its interviewers and questions.",
    section: "Setup",
    evaluationForm: true,
  },
  {
    name: "InterviewQuestions",
    path: "interview-questions",
    doctype: DocType.INTERVIEW_QUESTION,
    label: "Interview question",
    plural: "Interview questions",
    icon: "lucide-message-circle-question",
    description:
      "A question interviewers can ask, tagged with the skill it checks.",
    section: "Setup",
  },
  {
    name: "PipelineTemplates",
    path: "pipeline-templates",
    doctype: DocType.INTERVIEW_PIPELINE_TEMPLATE,
    label: "Pipeline template",
    plural: "Pipeline templates",
    icon: "lucide-workflow",
    description: "A list of stages a job's pipeline can start from.",
    section: "Setup",
  },
  {
    name: "EmailTemplates",
    path: "email-templates",
    doctype: DocType.EMAIL_TEMPLATE,
    label: "Email template",
    plural: "Email templates",
    icon: "lucide-mail",
    description: "An email the stages, reminders and offers send.",
    section: "Setup",
  },
  {
    name: "RejectionReasons",
    path: "rejection-reasons",
    doctype: DocType.REJECTION_REASON,
    label: "Rejection reason",
    plural: "Rejection reasons",
    icon: "lucide-ban",
    description:
      "Why a candidate is rejected, with the email they get. Only the hiring team sees the reason.",
    section: "Setup",
  },
  // frappe_appointment's, under its own names: listed only when it is installed and the
  // user can read them (Appointment Manager or System Manager; anyone for their own
  // availability).
  {
    name: "AppointmentGroups",
    path: "appointment-groups",
    doctype: DocType.APPOINTMENT_GROUP,
    label: "Appointment group",
    plural: "Appointment groups",
    icon: "lucide-calendar-check",
    description:
      "A booking page where candidates pick their own interview time, from the free times of its members.",
    section: "Frappe Appointment",
  },
  {
    name: "AppointmentAvailability",
    path: "appointment-availability",
    doctype: DocType.USER_APPOINTMENT_AVAILABILITY,
    label: "Appointment availability",
    plural: "Appointment availability",
    icon: "lucide-clock",
    description:
      "An interviewer's working hours and Google Calendar, which appointment groups offer times from.",
    section: "Frappe Appointment",
  },
];

/** A column of a Setup list: one of the doctype's In List View fields. */
export type RecordColumn = {
  fieldname: string;
  label: string;
  fieldtype: string;
};

export type RecordListRow = {
  name: string;
  title?: string | null;
  modified: string;
  [fieldname: string]: unknown;
};

export type RecordList = {
  has_more: boolean;
  rows: RecordListRow[];
  columns: RecordColumn[];
};

export type RecordSort = "modified" | "creation" | "name";

/** The sorts of a Setup list, with Desk's labels. */
export const RECORD_SORTS: readonly SortOption<RecordSort>[] = [
  { value: "modified", label: "Last Updated On", order: "desc" },
  { value: "creation", label: "Created On", order: "desc" },
  { value: "name", label: "ID", order: "asc" },
];

/** A Setup page with a record open in its dialog. */
export function recordRoute(page: string, name: string) {
  return { name: page, query: { open: name } };
}
