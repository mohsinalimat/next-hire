"""The Filter menu of every list page: the fields and operators Desk's list view
offers for the doctype (see the Desk-style filters in `next_hire/utils.py`)."""

import frappe

from next_hire.api.records import FORM_DOCTYPES
from next_hire.constants import JOB_APPLICANT, JOB_OPENING
from next_hire.utils import check_read, filter_fields

# The doctypes the list pages show.
LIST_DOCTYPES = (JOB_OPENING, JOB_APPLICANT, *FORM_DOCTYPES)


@frappe.whitelist(methods=["GET"])
def get_filter_meta(doctype: str) -> dict:
	"""`fields`: the Filter menu's fields, each with its operators."""
	if doctype not in LIST_DOCTYPES:
		frappe.throw(frappe._("{0} has no list page").format(doctype), frappe.PermissionError)
	check_read(doctype)
	return {"fields": filter_fields(doctype)}
