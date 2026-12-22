"""In-app notifications: Uses Frappe's Notification Log, filtered to Next Hire's notifications. Hiring-record @mentions link to their Next Hire pages. Future Next Hire notifications set their own `app` and `link`"""

from urllib.parse import quote

from frappe.utils import get_url

from next_hire.utils.constants import (
	APP_NAME,
	APP_ROUTE,
	COMMENT,
	HIRING_DOCTYPES,
	JOB_APPLICANT,
	JOB_OPENING,
	NOTIFICATION_MENTION,
)
from next_hire.utils.integrations.frappe_appointment import without_default_port

PAGE_PATHS = {JOB_APPLICANT: "candidates", JOB_OPENING: "jobs"}


def set_page_link(doc, method=None) -> None:
	"""Notification Log `validate`: route hiring-record mentions to Next Hire and candidate/job mentions to their pages instead of Desk forms. Run on every save to override links reset by other apps, leave other notifications unchanged"""
	if doc.type != NOTIFICATION_MENTION or doc.document_type not in HIRING_DOCTYPES:
		return
	doc.app = APP_NAME
	note = doc.source_name if doc.source_doctype == COMMENT else None
	if path := page_path(doc.document_type, doc.document_name, doc.type, note):
		doc.link = without_default_port(get_url(path))


def page_path(
	doctype: str | None, name: str | None, kind: str | None = None, note: str | None = None
) -> str | None:
	"""Return the Next Hire record page, or None if unavailable. Candidate mentions open the Activity tab at the specified `note`, if given."""
	if not (name and (folder := PAGE_PATHS.get(doctype))):
		return None
	path = f"{APP_ROUTE}/{folder}/{quote(name, safe='')}"
	if doctype == JOB_APPLICANT and kind == NOTIFICATION_MENTION:
		path += "?tab=activity&activity=notes"
		if note:
			path += f"&note={quote(note, safe='')}"
	return path
