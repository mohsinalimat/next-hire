"""People pickers: users with their name and image, for avatars."""

import frappe
from frappe.query_builder.functions import Coalesce

from next_hire.constants import HAS_ROLE, SYSTEM_USER, USER

# Users one search returns.
SEARCH_LIMIT = 10


@frappe.whitelist(methods=["GET"])
def search_users(txt: str = "", limit: int = SEARCH_LIMIT, role: str | None = None) -> list[dict]:
	"""Enabled desk users whose name or email matches `txt`, by name, with their image.
	With `role`, only the users who have that role (the Hiring Manager picker passes the
	role set in Next Hire Settings).

	Needs the select permission on User, the same as a Desk link field. Reads User
	without the doctype permissions after that check: Desk shows the name and image
	of any user to every desk user, and this returns nothing more.
	"""
	frappe.has_permission(USER, "select", throw=True)
	user = frappe.qb.DocType(USER)
	query = (
		frappe.qb.from_(user)
		.select(user.name, user.full_name, user.user_image)
		.where((user.enabled == 1) & (user.user_type == SYSTEM_USER))
		.orderby(Coalesce(user.full_name, user.name))
		.limit(min(max(int(limit), 1), SEARCH_LIMIT))
	)
	if role:
		has_role = frappe.qb.DocType(HAS_ROLE)
		query = query.where(
			user.name.isin(
				frappe.qb.from_(has_role)
				.select(has_role.parent)
				.where((has_role.parenttype == USER) & (has_role.role == role))
			)
		)
	if txt := txt.strip():
		pattern = f"%{txt}%"
		query = query.where(user.name.like(pattern) | user.full_name.like(pattern))
	return [
		{"user": row.name, "full_name": row.full_name or row.name, "image": row.user_image}
		for row in query.run(as_dict=True)
	]
