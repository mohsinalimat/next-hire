"""How well a candidate matches their job, from one or more match providers.

A provider is a function listed in the `next_hire_match_providers` hook of any app:

	next_hire_match_providers = ["my_app.matching.experience_match"]

It takes the Job Applicant document and returns None when it cannot score this
candidate, or a dict:

	{
		"provider": "experience",   # a short key
		"label": "Experience",      # shown on the Candidate page
		"score": 80,                # 0 to 100
		"weight": 1,                # optional, default 1
		"matched": ["Python"],      # optional, what counted for the candidate
		"missing": ["Go"],          # optional, what the job asks for and is missing
	}

The match score is the weighted mean of the scores returned. A provider can use
anything: skills, experience, location, screening answers or a language model. Next
Hire ships `skill_match`.
"""

import frappe
from frappe.utils import flt

from next_hire.constants import DESIGNATION, DESIGNATION_SKILL, JOB_OPENING

MATCH_PROVIDERS_HOOK = "next_hire_match_providers"


def calculate_match(applicant) -> dict:
	"""{"score": float | None, "providers": [result, ...]} for one applicant."""
	results = []
	for method_path in frappe.get_hooks(MATCH_PROVIDERS_HOOK):
		try:
			result = frappe.get_attr(method_path)(applicant)
		except Exception:
			frappe.log_error(f"Next Hire: match provider {method_path} failed for {applicant.name}")
			continue
		if result and result.get("score") is not None:
			results.append(
				{
					**result,
					"score": round(min(max(flt(result["score"]), 0), 100), 1),
					"weight": flt(result.get("weight", 1)) or 1,
				}
			)
	if not results:
		return {"score": None, "providers": []}
	total = sum(result["weight"] for result in results)
	score = sum(result["score"] * result["weight"] for result in results) / total
	return {"score": round(score, 1), "providers": results}


def skill_match(applicant) -> dict | None:
	"""Share of the designation's skills found in the resume.

	The designation is the applicant's own, or else their job's. None when it has no
	skills, so a job without skills gets no score instead of 0%.
	"""
	from next_hire.resume import applicant_skills

	designation = applicant.get("designation")
	if not designation and applicant.get("job_title"):
		designation = frappe.db.get_value(JOB_OPENING, applicant.job_title, "designation")
	if not designation:
		return None
	required = frappe.get_all(
		DESIGNATION_SKILL,
		filters={"parent": designation, "parenttype": DESIGNATION},
		pluck="skill",
		order_by="idx asc",
	)
	required = list(dict.fromkeys(skill for skill in required if skill))
	if not required:
		return None
	found = {skill.lower() for skill in applicant_skills(applicant)}
	matched = [skill for skill in required if skill.lower() in found]
	return {
		"provider": "skills",
		"label": "Skills",
		"score": 100 * len(matched) / len(required),
		"matched": matched,
		"missing": [skill for skill in required if skill not in matched],
	}
