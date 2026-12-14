"""Export of the Candidates and Jobs lists as CSV or Excel files.

An export reads the list with the page's own filters and sort (`candidate_page`,
`job_page`), and writes the fields the user picked in the Export dialog. The page's
fields have the text each cell shows: a column of the page gives one or more fields
(Candidate gives the name, the current role and the match), and the dialog ticks the
fields of the shown columns at first. The record's own fields (every Job Applicant or
Job Opening field the user may read) are offered too, with their labels as headers.

A list of up to INLINE_ROWS rows is written in the request. A longer one is written by
a background job into a private file of the user, which is kept for EXPORT_TTL seconds:
the same export asked again in that time gets that file at once.
"""

import base64
import csv
import hashlib
import io
import json
import math
from collections.abc import Callable
from dataclasses import dataclass
from html import unescape
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import frappe
from frappe import _
from frappe.model import no_value_fields
from frappe.utils import (
	add_to_date,
	cint,
	flt,
	get_datetime,
	get_url,
	getdate,
	now_datetime,
	strip_html,
	today,
)
from frappe.utils.xlsxutils import make_xlsx

from next_hire.api.candidates import _list_filters, _search_filters, candidate_page
from next_hire.api.jobs import _filters as job_filters
from next_hire.api.jobs import job_page
from next_hire.constants import (
	APP_NAME,
	APP_ROUTE,
	EXPORT_FOLDER,
	FILE,
	JOB_APPLICANT,
	JOB_OPENING,
	NOTIFICATION_ALERT,
	NOTIFICATION_LOG,
)
from next_hire.field_layout import CONTACT_FIELDS, WRITERS_ONLY
from next_hire.integrations.frappe_appointment import without_default_port
from next_hire.utils import active_statuses, check_read, list_count

# Rows written in the request; a longer list goes to a background job. 200 rows cost
# about what the list's own page costs, so the request holds a web worker no longer.
INLINE_ROWS = 200
# Rows one export writes at most, and rows read per query while it runs.
MAX_EXPORT_ROWS = 50_000
EXPORT_PAGE = 1000
# Seconds an export file is kept, and a running export is waited for.
EXPORT_TTL = 2 * 60 * 60
EXPORT_TIMEOUT = 30 * 60
EXPORT_FOLDER_PATH = f"Home/{EXPORT_FOLDER}"
EXPORT_SAVEPOINT = "next_hire_export"
EXPORT_PARAM = "export"

READY = "ready"
RUNNING = "running"
FAILED = "failed"
MISSING = "missing"

# File formats and their extensions.
FORMATS = {"csv": "csv", "xlsx": "xlsx"}
XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

# The record's own fields: their key prefix, the `column` that groups them in the dialog,
# and the field types left out (layout, tables, secrets and raw data).
DOC_PREFIX = "doc:"
DOC_COLUMN = "record"
SKIPPED_FIELDTYPES = {*no_value_fields, "Password", "JSON", "Code", "Signature", "Geolocation"}
HTML_FIELDTYPES = {"Text Editor", "HTML Editor", "Markdown Editor"}
# Record fields the app shows only with one more permission, as the Candidate page does:
# contact details to users who may email the candidate, the rejection reason to those
# who may edit them.
RESTRICTED_FIELDS = {JOB_APPLICANT: {"email": CONTACT_FIELDS, "write": WRITERS_ONLY}}

Row = dict


@dataclass(frozen=True)
class Field:
	"""One column of the file: its header, the page column it belongs to, and its cell."""

	key: str
	label: str
	column: str
	cell: Callable[[Row], object]


@dataclass(frozen=True)
class ExportList:
	doctype: str
	title: str
	params: tuple[str, ...]
	# The count's filters and or_filters, and one page of rows, for the params.
	count: Callable[[dict], tuple[list, list | None]]
	page: Callable[[dict, int, int], dict]
	page_fields: Callable[[], list[Field]]
	filename: Callable[[dict], str]

	def fields(self) -> list[Field]:
		"""The page's fields, then the record's own (a field the page already has under the
		same label, as Status, is not offered twice)."""
		page = self.page_fields()
		return [*page, *_doc_fields(self.doctype, {field.label.lower() for field in page})]


def _date(value) -> str:
	return getdate(value).isoformat() if value else ""


def _datetime(value) -> str:
	return get_datetime(value).strftime("%Y-%m-%d %H:%M") if value else ""


def _percent(value) -> int | None:
	# Rounds half up, as the page's Math.round does.
	return None if value is None else math.floor(value + 0.5)


def _subtitle(row: Row) -> str | None:
	"""The line under a candidate's name (`candidateSubtitle` in data/candidates.ts)."""
	title, company = row["current_title"], row["current_company"]
	if title and company:
		return f"{title} at {company}"
	return title or company or row["designation"]


def _next_step(step: dict | None) -> str | None:
	"""The words of the Next step cell (components/candidates/NextStep.vue)."""
	if not step:
		return None
	if step["kind"] == "offer":
		return "Waiting for offer reply"
	if step["kind"] == "feedback":
		return " · ".join(filter(None, ["Feedback pending", step["label"]]))
	day = getdate(step["date"]) if step["date"] else None
	return " · ".join(filter(None, [step["label"] or "Interview", day and f"{day:%a}, {day:%b} {day.day}"]))


def _candidate_fields() -> list[Field]:
	return [
		Field("candidate", "Candidate", "candidate", lambda row: row["applicant_name"]),
		Field("current_role", "Current role", "candidate", _subtitle),
		Field("match", "Match %", "candidate", lambda row: _percent(row["match_score"])),
		Field("role", "Role", "role", lambda row: row["job_title"]),
		Field("stage", "Stage", "stage", lambda row: row["stage"]),
		Field("status", "Status", "status", lambda row: row["status"]),
		Field("source", "Source", "source", lambda row: row["source"]),
		Field("applied", "Applied", "applied", lambda row: _date(row["applied_on"])),
		Field("overdue_days", "Overdue days", "next_step", lambda row: row["overdue_days"]),
		Field("next_step", "Next step", "next_step", lambda row: _next_step(row["next_step"])),
		Field("last_activity", "Last activity", "last_activity", lambda row: _datetime(row["last_activity"])),
		Field("owner", "Owner", "owner", lambda row: (row["owner"] or {}).get("full_name")),
	]


def _status_count(status: str) -> Callable[[Row], int | None]:
	return lambda job: None if job["status_counts"] is None else job["status_counts"].get(status, 0)


def _job_fields() -> list[Field]:
	return [
		Field("title", "Job title", "title", lambda job: job["title"]),
		Field("job_type", "Job type", "title", lambda job: job["job_type"]),
		Field("department", "Department", "title", lambda job: job["department"]),
		Field(
			"location",
			"Location",
			"title",
			lambda job: " · ".join(filter(None, [job["location"], job["work_mode"]])),
		),
		Field("employment_type", "Employment type", "title", lambda job: job["employment_type"]),
		Field("state", "Status", "state", lambda job: job["state"].title()),
		Field("priority", "Priority", "priority", lambda job: job["priority"]),
		Field("filled", "Filled", "openings", lambda job: job["filled"]),
		Field("openings", "Openings", "openings", lambda job: job["vacancies"]),
		# One field per active status, the Applicant status bar's legend.
		*(
			Field(f"status:{status}", status, "statuses", _status_count(status))
			for status in active_statuses()
		),
		Field("new", "New", "new", lambda job: job["new"]),
		Field("days_open", "Days open", "days_open", lambda job: job["days_open"]),
		Field(
			"team",
			"Hiring team",
			"team",
			lambda job: ", ".join(f"{member['full_name']} ({member['role']})" for member in job["team"]),
		),
		Field("last_activity", "Last activity", "last_activity", lambda job: _datetime(job["last_activity"])),
	]


def _doc_fields(doctype: str, taken: set[str]) -> list[Field]:
	"""Every field of the doctype the user may read (Frappe's permission levels), in the
	form's order, with its label as the header. Hidden fields are left out, as the Filter
	menu does."""
	meta = frappe.get_meta(doctype)
	readable = set(meta.get_permitted_fieldnames(permission_type="read", with_virtual_fields=False))
	for ptype, fieldnames in RESTRICTED_FIELDS.get(doctype, {}).items():
		if not frappe.has_permission(doctype, ptype):
			readable -= set(fieldnames)
	fields = [Field(f"{DOC_PREFIX}name", _("ID"), DOC_COLUMN, lambda row: row["doc"].get("name"))]
	for df in meta.fields:
		label = _(df.label or "")
		if (
			df.fieldname not in readable
			or df.hidden
			or df.fieldtype in SKIPPED_FIELDTYPES
			or not label
			or label.lower() in taken
		):
			continue
		fields.append(
			Field(
				f"{DOC_PREFIX}{df.fieldname}",
				label,
				DOC_COLUMN,
				_doc_cell(df.fieldname, df.fieldtype, df.options),
			)
		)
	return fields


def _doc_cell(fieldname: str, fieldtype: str, options: str | None = None) -> Callable[[Row], object]:
	"""A record field's value as a spreadsheet reads it: dates as dates, Check as Yes or
	No, a Rating as its stars (Frappe stores 0 to 1), rich text as plain text, numbers as
	numbers."""

	def cell(row: Row):
		value = row["doc"].get(fieldname)
		if value is None or value == "":
			return None
		if fieldtype == "Date":
			return _date(value)
		if fieldtype == "Datetime":
			return _datetime(value)
		if fieldtype == "Check":
			return _("Yes") if value else _("No")
		if fieldtype == "Rating":
			# Options holds the number of stars, 5 when empty; a half star stays a half.
			stars = round(flt(value) * (cint(options) or 5), 1)
			return int(stars) if stars.is_integer() else stars
		if fieldtype in HTML_FIELDTYPES:
			# Tags out, then entities decoded: "&amp;" reads "&".
			return unescape(strip_html(str(value))).strip()
		return value if isinstance(value, int | float) else str(value)

	return cell


def _list_label(list_name: str) -> str:
	"""The list's name in the notifications, translated."""
	return _("the Candidates list") if list_name == "candidates" else _("the Jobs list")


LISTS = {
	"candidates": ExportList(
		doctype=JOB_APPLICANT,
		title="Candidates",
		params=("job", "status", "search", "conditions", "overdue", "all_jobs", "sort", "order"),
		count=lambda p: (
			_list_filters(
				p.get("job"),
				p.get("status"),
				p.get("conditions"),
				p.get("overdue"),
				p.get("search"),
				p.get("all_jobs"),
			),
			_search_filters(p.get("search")),
		),
		page=lambda p, offset, limit: candidate_page(**p, offset=offset, limit=limit),
		page_fields=_candidate_fields,
		filename=lambda p: f"candidates-{p.get('job') or 'all'}-{today()}",
	),
	"jobs": ExportList(
		doctype=JOB_OPENING,
		title="Jobs",
		params=("state", "search", "department", "conditions", "designation", "sort", "order"),
		count=lambda p: (
			job_filters(
				p.get("state"),
				p.get("search"),
				p.get("department"),
				p.get("conditions"),
				p.get("designation"),
			),
			None,
		),
		page=lambda p, offset, limit: job_page(**p, offset=offset, limit=limit),
		page_fields=_job_fields,
		filename=lambda p: f"jobs-{today()}",
	),
}


@frappe.whitelist(methods=["GET"])
def get_export_fields(list_name: str) -> dict:
	"""The fields the Export dialog offers: the page's, in the list's column order, each
	with the page column it belongs to, then the record's own (`column` "record")."""
	spec = _spec(list_name)
	check_read(spec.doctype)
	return {
		"doctype": spec.doctype,
		"fields": [
			{"key": field.key, "label": field.label, "column": field.column} for field in spec.fields()
		],
	}


@frappe.whitelist(methods=["POST"])
def export_list(
	list_name: str,
	params: str | dict,
	fields: str | list,
	file_format: str = "csv",
	page: str | None = None,
) -> dict:
	"""Export a list with its `params` (filters and sort), in the picked `fields` and
	their order, as `file_format` (csv or xlsx).

	Returns the file for a short list (`csv` text, or `content` in base64 for Excel), the
	file (`file_url`) of the same export made in the last EXPORT_TTL seconds, or `running`
	with the `id` to ask `get_export` with. A background export ends with a notification
	that opens `page` (the list's Next Hire page, path and query) and downloads the file there.
	"""
	spec, params, fields = _parse(list_name, params, fields)
	if file_format not in FORMATS:
		frappe.throw(_("Unknown file format: {0}").format(file_format))
	page = _page_path(page)
	check_read(spec.doctype)
	key = _key(list_name, params, fields, file_format)

	# A running export, or its file while it is kept. A failed one is tried again.
	cached = frappe.cache.get_value(_cache_key(key))
	if cached and (cached["status"] == RUNNING or (cached["status"] == READY and _file_exists(cached))):
		return {**cached, "id": key}

	filters, or_filters = spec.count(params)
	if not list_count(spec.doctype, filters, or_filters=or_filters, limit=INLINE_ROWS)["more"]:
		table, rows, truncated = _read(spec, params, fields)
		content = _render(table, file_format, spec.title)
		return {
			"status": READY,
			**(
				{"csv": content}
				if file_format == "csv"
				else {"content": base64.b64encode(content).decode(), "content_type": XLSX_TYPE}
			),
			"file_name": f"{spec.filename(params)}.{FORMATS[file_format]}",
			"rows": rows,
			"truncated": truncated,
		}

	_remember(key, {"status": RUNNING}, EXPORT_TIMEOUT)
	try:
		_enqueue(list_name, params, fields, file_format, key, page)
	except Exception:
		# Not queued: forget the mark, so Export again tries again instead of waiting.
		frappe.cache.delete_value(_cache_key(key))
		raise
	return {"status": RUNNING, "id": key}


def _enqueue(list_name: str, params: dict, fields: list[str], file_format: str, key: str, page) -> None:
	frappe.enqueue(
		build_export,
		queue="long",
		timeout=EXPORT_TIMEOUT,
		job_id=f"next_hire:export:{frappe.session.user}:{key}",
		deduplicate=True,
		list_name=list_name,
		params=params,
		fields=fields,
		file_format=file_format,
		key=key,
		page=page,
	)


@frappe.whitelist(methods=["GET"])
def get_export(export_id: str) -> dict:
	"""Where the user's export is: running, ready with its file, failed, or gone."""
	if not isinstance(export_id, str):
		frappe.throw(_("Unknown export"))
	cached = frappe.cache.get_value(_cache_key(export_id))
	if not cached or (cached["status"] == READY and not _file_exists(cached)):
		return {"status": MISSING, "id": export_id}
	return {**cached, "id": export_id}


def build_export(
	list_name: str,
	params: dict,
	fields: list[str],
	key: str,
	page: str | None = None,
	file_format: str = "csv",
) -> None:
	"""The background job of `export_list`, run as the user who asked for it. The user gets
	a notification when it ends, also when they left the page."""
	spec = LISTS[list_name]
	frappe.db.savepoint(EXPORT_SAVEPOINT)
	try:
		table, rows, truncated = _read(spec, params, fields)
		file = frappe.get_doc(
			{
				"doctype": FILE,
				"file_name": f"{spec.filename(params)}.{FORMATS[file_format]}",
				"folder": _export_folder(),
				"is_private": 1,
				"content": _render(table, file_format, spec.title),
			}
		)
		# The file holds only rows the user could read in the list, and stays theirs:
		# a private File opens for its owner only.
		file.insert(ignore_permissions=True)
		_remember(
			key,
			{
				"status": READY,
				"file_url": file.file_url,
				"file_name": file.file_name,
				"rows": rows,
				"truncated": truncated,
				"made_at": str(now_datetime()),
			},
			EXPORT_TTL,
		)
	except Exception:
		# Drop the half-written file, then keep the error log and the notice.
		frappe.db.rollback(save_point=EXPORT_SAVEPOINT)
		frappe.log_error(title=f"Next Hire export of {list_name} failed")
		_remember(key, {"status": FAILED, "error": _("The export failed. Try again.")}, EXPORT_TTL)
		_notify(
			_("Your export of {0} failed. Open the list to try again.").format(_list_label(list_name)), page
		)
		return

	# Outside the try: the file is kept even if the notice fails (the job runner logs that).
	more = _(" The first {0} rows: narrow the filters for the rest.").format(f"{rows:,}") if truncated else ""
	_notify(
		_("Your export of {0} is ready to download ({1} rows).").format(_list_label(list_name), f"{rows:,}")
		+ more,
		_with_query(page, **{EXPORT_PARAM: key}),
	)


def delete_old_exports() -> None:
	"""Hourly: delete the export files older than EXPORT_TTL, and their "ready to download" notifications, so Notifications never keep a link to a file that is gone.
	A notice is made just after its file, so both go together. A failed export's notice
	has no file: it stays, for Frappe's own cleanup of Notification Log."""
	cutoff = add_to_date(now_datetime(), seconds=-EXPORT_TTL)
	for name in frappe.get_all(
		FILE,
		filters={"folder": EXPORT_FOLDER_PATH, "is_folder": 0, "creation": ["<", cutoff]},
		pluck="name",
	):
		frappe.delete_doc(FILE, name, ignore_permissions=True)
	frappe.db.delete(
		NOTIFICATION_LOG,
		{
			"app": APP_NAME,
			"type": NOTIFICATION_ALERT,
			"link": ["like", f"%{EXPORT_PARAM}=%"],
			"creation": ["<", cutoff],
		},
	)


def _read(spec: ExportList, params: dict, fields: list[str]) -> tuple[list[list], int, bool]:
	"""The table (headers first), its row count, and whether rows past MAX_EXPORT_ROWS were
	left out.

	Pages are read by offset, so a row that moves while the export runs (its last
	activity changed) could come twice: each name is written once.
	"""
	by_key = {field.key: field for field in spec.fields()}
	picked = [by_key[key] for key in fields]
	# The record fields are read per page, in one query, with the user's permissions.
	columns = [key.removeprefix(DOC_PREFIX) for key in fields if key.startswith(DOC_PREFIX)]
	table = [[field.label for field in picked]]
	seen, offset, has_more = set(), 0, True
	while has_more and offset < MAX_EXPORT_ROWS:
		page = spec.page(params, offset, min(EXPORT_PAGE, MAX_EXPORT_ROWS - offset))
		offset += len(page["rows"])
		has_more = page["has_more"]
		docs = _docs(spec.doctype, columns, [row["name"] for row in page["rows"]])
		for row in page["rows"]:
			if row["name"] in seen:
				continue
			seen.add(row["name"])
			row = {**row, "doc": docs.get(row["name"], {})}
			table.append([field.cell(row) for field in picked])
	return table, len(table) - 1, has_more


def _docs(doctype: str, columns: list[str], names: list[str]) -> dict[str, dict]:
	if not columns or not names:
		return {}
	rows = frappe.get_list(
		doctype,
		fields=list(dict.fromkeys(["name", *columns])),
		filters=[["name", "in", names]],
		limit=len(names),
		order_by=None,
	)
	return {row.name: row for row in rows}


def _render(table: list[list], file_format: str, title: str) -> str | bytes:
	"""CSV text, or the bytes of an Excel workbook. Excel keeps numbers as numbers, and
	`make_xlsx` writes a text that looks like a formula as text."""
	if file_format == "xlsx":
		return make_xlsx(table, title).getvalue()
	out = io.StringIO()
	# The byte order mark makes Excel read the file as UTF-8 (names with accents, ₹).
	out.write("\ufeff")
	writer = csv.writer(out, lineterminator="\n")
	writer.writerows([_cell(value) for value in row] for row in table)
	return out.getvalue()


def _cell(value):
	"""A text that a spreadsheet would run as a formula (= + - @) is kept as text."""
	if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
		return f"'{value}"
	return "" if value is None else value


def _spec(list_name) -> ExportList:
	spec = LISTS.get(list_name) if isinstance(list_name, str) else None
	if not spec:
		frappe.throw(_("Unknown list: {0}").format(list_name))
	return spec


def _parse(list_name, params, fields) -> tuple[ExportList, dict, list[str]]:
	spec = _spec(list_name)
	params = frappe.parse_json(params) if isinstance(params, str) else params
	fields = frappe.parse_json(fields) if isinstance(fields, str) else fields
	if not isinstance(params, dict) or not isinstance(fields, list):
		frappe.throw(_("Export needs the list's params and fields"))
	# Only the list's own params, as plain values: a list or dict could carry a filter.
	params = {key: value for key, value in params.items() if key in spec.params and value is not None}
	if any(not isinstance(value, str | int | float | bool) for value in params.values()):
		frappe.throw(_("Export params must be plain values"))
	known = {field.key for field in spec.fields()}
	fields = list(dict.fromkeys(key for key in fields if isinstance(key, str) and key in known))
	if not fields:
		frappe.throw(_("Pick at least one field to export"))
	return spec, params, fields


def _page_path(page) -> str | None:
	"""The Next Hire page to open from the notification: a path in the app, with its query.
	Anything else (another site, Desk) is dropped, so the link cannot lead elsewhere."""
	if not isinstance(page, str):
		return None
	parts = urlsplit(page)
	if parts.scheme or parts.netloc or not parts.path.startswith(f"{APP_ROUTE}/") or ".." in parts.path:
		return None
	return urlunsplit(("", "", parts.path, parts.query, ""))


def _with_query(page: str | None, **values) -> str | None:
	if not page:
		return None
	parts = urlsplit(page)
	query = [(key, value) for key, value in parse_qsl(parts.query) if key not in values]
	return urlunsplit(("", "", parts.path, urlencode([*query, *values.items()]), ""))


def _notify(subject: str, page: str | None) -> None:
	"""An Alert in the user's Notifications (in the app and in Desk's bell; Frappe sends no
	email for an Alert). It is about the user's own export, so no permission is needed."""
	frappe.get_doc(
		{
			"doctype": NOTIFICATION_LOG,
			"for_user": frappe.session.user,
			"type": NOTIFICATION_ALERT,
			"subject": subject,
			"app": APP_NAME,
			"link": without_default_port(get_url(page)) if page else None,
		}
	).insert(ignore_permissions=True)


def _key(list_name: str, params: dict, fields: list[str], file_format: str) -> str:
	text = json.dumps([list_name, params, fields, file_format], sort_keys=True)
	return hashlib.sha1(text.encode()).hexdigest()[:20]


def _cache_key(key: str) -> str:
	# Per user: two users with the same filters may see different rows.
	return f"next_hire:export:{frappe.session.user}:{key}"


def _remember(key: str, value: dict, seconds: int) -> None:
	frappe.cache.set_value(_cache_key(key), value, expires_in_sec=seconds)


def _file_exists(cached: dict) -> bool:
	return bool(frappe.db.exists(FILE, {"file_url": cached["file_url"], "folder": EXPORT_FOLDER_PATH}))


def _export_folder() -> str:
	if not frappe.db.exists(FILE, EXPORT_FOLDER_PATH):
		# A folder of the site, made once; each user's files in it stay private.
		frappe.get_doc(
			{"doctype": FILE, "file_name": EXPORT_FOLDER, "is_folder": 1, "folder": "Home"}
		).insert(ignore_permissions=True, ignore_if_duplicate=True)
	return EXPORT_FOLDER_PATH
