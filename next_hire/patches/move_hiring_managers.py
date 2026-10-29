import frappe

from next_hire.constants import HIRING_MANAGERS_FIELD, JOB_HIRING_MANAGER, JOB_OPENING


def execute():
	"""A job had one hiring manager (`custom_nh_hiring_manager`); it now has a list
	(`custom_nh_hiring_managers`, rows of Job Hiring Manager). Each job's manager becomes
	the first of its list, unless the job has a list already.

	A patch, so it runs once: after migrate, `setup.make_custom_fields` removes the old
	field, but its column stays in the table, so a step on every migrate would bring back
	a manager HR removed."""
	if not frappe.db.has_column(JOB_OPENING, "custom_nh_hiring_manager"):
		return
	listed = set(
		frappe.get_all(
			JOB_HIRING_MANAGER,
			filters={"parenttype": JOB_OPENING, "parentfield": HIRING_MANAGERS_FIELD},
			pluck="parent",
			distinct=True,
		)
	)
	# The query builder, not get_all: the old field may already be gone from the meta.
	table = frappe.qb.DocType(JOB_OPENING)
	old = table.custom_nh_hiring_manager
	for job, user in (
		frappe.qb.from_(table).select(table.name, old).where(old.isnotnull() & (old != "")).run()
	):
		if job in listed:
			continue
		frappe.get_doc(
			{
				"doctype": JOB_HIRING_MANAGER,
				"parent": job,
				"parenttype": JOB_OPENING,
				"parentfield": HIRING_MANAGERS_FIELD,
				"idx": 1,
				"user": user,
			}
		).db_insert()
