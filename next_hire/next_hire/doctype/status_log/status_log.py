# Copyright (c) 2026, rtCamp and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from next_hire.constants import STATUS_LOG
from next_hire.next_hire.doctype.stage_log.stage_log import applicant_log_conditions


class StatusLog(Document):
	pass


# A Status Log follows its Job Applicant, as a Stage Log does: one log uses Stage Log's `has_permission` (hooks.py), and lists use the same condition.


def get_permission_query_conditions(user: str | None = None) -> str:
	return applicant_log_conditions(STATUS_LOG, user)
