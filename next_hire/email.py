"""Sends an Email Template and logs it on a document's timeline."""

import frappe
from frappe.desk.form.load import get_document_email
from frappe.email.email_body import get_message_id
from frappe.utils import get_string_between

from next_hire.constants import COMMUNICATION, EMAIL_TEMPLATE

# Functions called with (template, context) that return email options: `sender`
# and `send_after`. An app can keep its own sender address or delivery time.
EMAIL_OPTIONS_HOOK = "next_hire_email_options"


def send_template(
	template: str,
	recipients: list[str],
	context: dict,
	reference_doctype: str,
	reference_name: str,
	check_permission: bool = True,
) -> str | None:
	"""Render the template with `context` and email it to `recipients`.

	- Logged as one Communication on the reference document, so it shows on its timeline.
	- Each recipient gets their own copy, without the others' addresses.
	- Sent from the template's sender (`next_hire_email_options`), else the outgoing
	  email account's default sender, never from the user who triggered it: a candidate
	  who applies on the website is Guest.
	- Replies go to the document's email address, and there is no unsubscribe link:
	  these are transactional emails about the candidate's application.

	With `check_permission`, the user needs the email permission on the document: use it
	for a user's action (Nudge, Remind). Emails the system sends on its own (stage emails,
	reminders) pass False. Returns the Communication name, or None without recipients.
	"""
	recipients = sorted({email.strip() for email in recipients if email and email.strip()})
	if not recipients:
		return None
	if check_permission:
		frappe.has_permission(reference_doctype, "email", doc=reference_name, throw=True)

	template_doc = frappe.get_doc(EMAIL_TEMPLATE, template)
	email = template_doc.get_formatted_email(context)
	options = {}
	for method_path in frappe.get_hooks(EMAIL_OPTIONS_HOOK):
		options.update(frappe.get_attr(method_path)(template_doc, context) or {})
	sender = options.get("sender") or None

	communication = frappe.get_doc(
		{
			"doctype": COMMUNICATION,
			"subject": email["subject"],
			"content": email["message"],
			"communication_medium": "Email",
			"communication_type": "Communication",
			"sent_or_received": "Sent",
			"sender": sender,
			"recipients": ", ".join(recipients),
			"reference_doctype": reference_doctype,
			"reference_name": reference_name,
			"email_template": template,
			"message_id": get_string_between("<", get_message_id(), ">"),
			"has_attachment": 0,
		}
	)
	# The caller checked the action; the email is its follow-up.
	communication.insert(ignore_permissions=True)

	frappe.sendmail(
		recipients=recipients,
		sender=sender,
		send_after=options.get("send_after"),
		subject=email["subject"],
		message=email["message"],
		reference_doctype=reference_doctype,
		reference_name=reference_name,
		reply_to=get_document_email(reference_doctype, reference_name),
		communication=communication.name,
		add_unsubscribe_link=0,
	)
	return communication.name
