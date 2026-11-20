"""The signed-in user's own account, for the Account panels of Settings.

Profile edits a few fields of their User; Notifications edits their stock Notification
Settings, the same record as Desk's. Each endpoint works only on the user's own
records, saved as documents, so Frappe's permissions and validation apply.
"""

import frappe
from frappe import _
from frappe.desk.doctype.notification_settings.notification_settings import create_notification_settings
from frappe.utils import cint

from next_hire.constants import EMPLOYEE, EMPLOYEE_ACTIVE, NOTIFICATION_SETTINGS, USER
from next_hire.utils import designations_of

# The essentials only: the rest of User belongs to Desk. The photo is saved on its own,
# with Frappe's upload and `frappe.client.set_value`, as Frappe CRM does.
PROFILE_FIELDS = ("first_name", "last_name", "mobile_no", "user_image")
# What Notification Settings offers, minus the open documents list and the read flag.
NOTIFICATION_FIELDS = (
	"enabled",
	"enable_email_notifications",
	"enable_email_mention",
	"enable_email_assignment",
	"enable_email_threads_on_assigned_document",
	"enable_email_share",
	"enable_email_event_reminders",
)


# The role the profile names, the highest the user holds.
ROLE_LABELS = (
	("System Manager", "Admin"),
	("HR Manager", "HR Manager"),
	("HR User", "HR User"),
	("Interviewer", "Interviewer"),
)


@frappe.whitelist(methods=["GET"])
def get_profile() -> dict:
	"""The user's name, photo, phone and email, and for the line under their name: their
	designation and company (from their active Employee) and their highest hiring role."""
	user = _own_user()
	row = frappe.db.get_value(USER, user, ["email", "full_name", *PROFILE_FIELDS], as_dict=True)
	roles = set(frappe.get_roles(user))
	company = frappe.db.get_value(
		EMPLOYEE, {"user_id": user, "status": EMPLOYEE_ACTIVE}, "company"
	) or frappe.defaults.get_user_default("Company")
	return {
		**row,
		"designation": designations_of([user]).get(user),
		"company": company,
		"role": next((label for role, label in ROLE_LABELS if role in roles), None),
	}


@frappe.whitelist(methods=["POST"])
def save_profile(values: str | dict) -> dict:
	"""Save the profile fields given in `values`; other fields are ignored."""
	user = _own_user()
	values = frappe.parse_json(values)
	doc = frappe.get_doc(USER, user)
	doc.update({field: values[field] for field in PROFILE_FIELDS if field in values})
	if not (doc.first_name or "").strip():
		frappe.throw(_("First name is required"))
	doc.save()
	return get_profile()


@frappe.whitelist(methods=["GET"])
def get_notifications() -> dict:
	"""The user's notification choices, or the defaults before they first save them."""
	user = _own_user()
	if not frappe.db.exists(NOTIFICATION_SETTINGS, user):
		# Not made yet: the doctype's defaults. A GET does not write; saving makes it.
		meta = frappe.get_meta(NOTIFICATION_SETTINGS)
		return {field: cint(meta.get_field(field).default) for field in NOTIFICATION_FIELDS}
	return frappe.db.get_value(NOTIFICATION_SETTINGS, user, NOTIFICATION_FIELDS, as_dict=True)


@frappe.whitelist(methods=["POST"])
def save_notifications(values: str | dict) -> dict:
	"""Save the notification choices given in `values` (each 0 or 1)."""
	user = _own_user()
	values = frappe.parse_json(values)
	if not frappe.db.exists(NOTIFICATION_SETTINGS, user):
		create_notification_settings(user)
	doc = frappe.get_doc(NOTIFICATION_SETTINGS, user)
	doc.update({field: 1 if values[field] else 0 for field in NOTIFICATION_FIELDS if field in values})
	doc.save()
	return get_notifications()


def _own_user() -> str:
	user = frappe.session.user
	if user == "Guest":
		frappe.throw(_("Sign in to change your account"), frappe.PermissionError)
	return user
