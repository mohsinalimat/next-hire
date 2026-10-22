"""Resume information: the text of the resume, the skills found in it, and the match score.

The resume is read from the applicant's `resume_attachment` (PDF, DOCX or plain text).
Skills are the Skill records whose name appears in the text as a whole word. The match
score comes from `next_hire.matching`.

Parsing runs in the background after an applicant is created, or when the resume or
the designation changes. Results are written with `db.set_value`, so they do not start
another save.
"""

import io
import re
import zipfile

import frappe

from next_hire.constants import FILE, JOB_APPLICANT, SKILL

# Text kept on the applicant. A resume is a few pages; this keeps a runaway file small.
MAX_TEXT_LENGTH = 100_000
# Pages read from a PDF.
MAX_PDF_PAGES = 20


def on_applicant_update(doc, method=None) -> None:
	"""Parse again when the resume changes, and match again when the designation changes."""
	# After insert, `has_value_changed` is always true.
	if doc.has_value_changed("resume_attachment"):
		enqueue(doc.name, parse=True)
	elif doc.has_value_changed("designation") or doc.has_value_changed("job_title"):
		enqueue(doc.name, parse=False)


def enqueue(applicant: str, parse: bool = True) -> None:
	frappe.enqueue(
		process_applicant,
		queue="long",
		applicant=applicant,
		parse=parse,
		enqueue_after_commit=True,
		job_id=f"next_hire:resume:{applicant}",
		deduplicate=True,
	)


def process_applicant(applicant: str, parse: bool = True) -> None:
	from next_hire.matching import calculate_match

	doc = frappe.get_doc(JOB_APPLICANT, applicant)
	values = {}
	if parse:
		text = resume_text(doc.resume_attachment)
		skills = find_skills(text)
		values = {"custom_nh_resume_text": text or None, "custom_nh_skills": "\n".join(skills) or None}
		doc.update(values)
	match = calculate_match(doc)
	values.update(
		{
			"custom_nh_match_score": match["score"],
			"custom_nh_match_details": frappe.as_json(match["providers"]) if match["providers"] else None,
		}
	)
	frappe.db.set_value(JOB_APPLICANT, applicant, values, update_modified=False)


def resume_text(file_url: str | None) -> str:
	"""Plain text of an attached resume. Empty when there is none or it cannot be read."""
	if not file_url:
		return ""
	name = frappe.db.get_value(FILE, {"file_url": file_url}, "name")
	if not name:
		return ""
	try:
		content = frappe.get_doc(FILE, name).get_content()
		text = extract_text(file_url, content)
	except Exception:
		frappe.log_error(f"Next Hire: could not read the resume {file_url}")
		return ""
	text = re.sub(r"[ \t]+", " ", text)
	text = re.sub(r"\n\s*\n+", "\n\n", text).strip()
	return text[:MAX_TEXT_LENGTH]


def extract_text(file_url: str, content: bytes | str) -> str:
	if isinstance(content, str):
		return content
	extension = file_url.rsplit(".", 1)[-1].lower() if "." in file_url else ""
	if extension == "pdf" or content[:4] == b"%PDF":
		from pypdf import PdfReader

		reader = PdfReader(io.BytesIO(content))
		return "\n".join(page.extract_text() or "" for page in reader.pages[:MAX_PDF_PAGES])
	if extension == "docx":
		with zipfile.ZipFile(io.BytesIO(content)) as archive:
			xml = archive.read("word/document.xml").decode("utf-8", "ignore")
		xml = re.sub(r"</w:p>", "\n", xml)
		return re.sub(r"<[^>]+>", "", xml)
	if extension in ("txt", "md", ""):
		return content.decode("utf-8", "ignore")
	return ""


def find_skills(text: str) -> list[str]:
	"""Skill records named in the text, as whole words, case-insensitive. In Skill order."""
	if not text:
		return []
	lowered = text.lower()
	found = []
	for skill in all_skills():
		term = skill.lower().strip()
		if term and re.search(rf"(?<![\w+#.]){re.escape(term)}(?![\w+#])", lowered):
			found.append(skill)
	return found


def all_skills() -> list[str]:
	return frappe.get_all(SKILL, pluck="name", order_by="name asc")


def applicant_skills(doc) -> list[str]:
	return [line.strip() for line in (doc.get("custom_nh_skills") or "").splitlines() if line.strip()]


@frappe.whitelist(methods=["POST"])
def refresh(name: str) -> None:
	"""Parse the resume and match again now, for the Recalculate action."""
	frappe.has_permission(JOB_APPLICANT, "write", doc=name, throw=True)
	enqueue(name, parse=True)
