import frappe
from frappe import _
from frappe.sessions import get_csrf_token
from frappe.utils import get_system_timezone

from next_hire.constants import (
	APP_DOCTYPES,
	ENTRY_DOCTYPES,
	GUEST,
	LOGIN_ROUTE,
	REDIRECT_STATUS,
	SYSTEM_USER,
	USER,
)
from next_hire.integrations import frappe_appointment
from next_hire.utils import is_hr_staff

no_cache = 1


def get_context(context):
	if frappe.session.user == GUEST:
		path = frappe.local.request.path.lstrip("/")
		frappe.local.flags.redirect_location = f"{LOGIN_ROUTE}?redirect-to=/{path}"
		redirect = frappe.Redirect()
		redirect.http_status_code = REDIRECT_STATUS
		raise redirect

	check_app_access()
	context.boot = get_boot()
	return context


# The Vite dev server serves the page without Frappe, so it fetches the boot
# data here instead.
# GET, because the dev page has no CSRF token until this call returns.
@frappe.whitelist(methods=["GET"], allow_guest=True)
def get_context_for_dev() -> dict:
	if not frappe.conf.developer_mode:
		frappe.throw(_("This method is only meant for developer mode"), frappe.PermissionError)

	if frappe.session.user != GUEST:
		check_app_access()
	return get_boot()


def check_app_access() -> None:
	if not has_app_access():
		frappe.throw(_("You do not have permission to access"), frappe.PermissionError)


def has_app_access() -> bool:
	"""Desk users only, website users never get in."""
	if frappe.get_cached_value(USER, frappe.session.user, "user_type") != SYSTEM_USER:
		return False
	return any(frappe.has_permission(doctype, "read") for doctype in ENTRY_DOCTYPES)


def get_boot() -> dict:
	user = frappe.session.user
	boot = {"csrf_token": get_csrf_token(), "user": user}
	if user == GUEST:
		return boot

	user_doc = frappe.get_cached_value(USER, user, ["full_name", "first_name", "user_image"], as_dict=True)
	boot.update(
		{
			"full_name": user_doc.full_name or user,
			"first_name": user_doc.first_name or user_doc.full_name or user,
			"user_image": user_doc.user_image,
			"can_read": _permitted("read"),
			"can_write": _permitted("write"),
			"can_create": _permitted("create"),
			"can_delete": _permitted("delete"),
			"can_submit": _permitted("submit"),
			"can_cancel": _permitted("cancel"),
			# Interview times are in the site's time zone, whatever the browser's is.
			"time_zone": get_system_timezone(),
			# Optional apps Next Hire works with when they are installed.
			"frappe_appointment": frappe_appointment.installed(),
			# HR staff (HR_STAFF_ROLES) see every card on Home; a panel member sees their own interviews.
			"hr_staff": is_hr_staff(),
		}
	)
	return boot


def _permitted(ptype: str) -> list[str]:
	doctypes = (*APP_DOCTYPES, *frappe_appointment.app_doctypes())
	if ptype in ("submit", "cancel"):
		# Administrator passes every check; only submittable doctypes can be submitted.
		doctypes = [doctype for doctype in doctypes if frappe.get_meta(doctype).is_submittable]
	return [doctype for doctype in doctypes if frappe.has_permission(doctype, ptype)]
