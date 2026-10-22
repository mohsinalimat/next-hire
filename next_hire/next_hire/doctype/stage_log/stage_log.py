# Copyright (c) 2026, rtCamp and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from next_hire.constants import JOB_APPLICANT


class StageLog(Document):
	pass


# A Stage Log shows a candidate's ID, stages and who moved them, so a user reads a
# log only when they can read its Job Applicant. The role rules alone would let a
# recruiter limited to some jobs read every candidate's history.


def get_permission_query_conditions(user: str | None = None) -> str:
	"""Lists: only logs of applicants the user can read, with the same user
	permissions and query conditions as the Job Applicant list. No condition when
	the user can read every applicant."""
	applicants = frappe.get_list(JOB_APPLICANT, fields=["name"], user=user, order_by=None, run=False)
	sql = applicants.get_sql()
	if " WHERE " not in sql:
		return ""
	return f"`tabStage Log`.`applicant` in ({sql})"


def has_permission(doc, ptype: str = "read", user: str | None = None) -> bool:
	"""One log: the user must be able to read its Job Applicant."""
	if not doc.applicant:
		return True
	return bool(frappe.has_permission(JOB_APPLICANT, "read", doc=doc.applicant, user=user))
