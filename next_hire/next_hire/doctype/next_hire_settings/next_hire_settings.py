# Copyright (c) 2026, rtCamp and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_time, validate_url

from next_hire.constants import JOB_APPLICANT


class NextHireSettings(Document):
	def validate(self):
		self.validate_assignment_status()
		self.validate_careers_site()
		self.validate_scheduling_hours()

	def validate_assignment_status(self):
		"""The assignment status is one of the site's Job Applicant statuses."""
		self.assignment_status = (self.assignment_status or "").strip() or None
		if not self.assignment_status:
			return
		options = (frappe.get_meta(JOB_APPLICANT).get_options("status") or "").split("\n")
		if self.assignment_status not in options:
			frappe.throw(
				_("{0} is not a Job Applicant status. Pick one of: {1}").format(
					frappe.bold(self.assignment_status), ", ".join(option for option in options if option)
				)
			)

	def validate_scheduling_hours(self):
		"""The scheduling day ends after it starts, with room for one start time."""
		if not (self.interview_day_start and self.interview_day_end):
			return
		start, end = get_time(self.interview_day_start), get_time(self.interview_day_end)
		if (end.hour * 60 + end.minute) - (start.hour * 60 + start.minute) < int(self.slot_interval or 30):
			frappe.throw(_("Day Ends must be after Day Starts"))

	def validate_careers_site(self):
		"""The careers site is an http or https address, stored without a trailing slash.
		The job path starts with a slash."""
		url = (self.careers_site_url or "").strip().rstrip("/")
		if url and not validate_url(url, valid_schemes=["http", "https"]):
			frappe.throw(_("Careers Site URL must start with http:// or https://"))
		self.careers_site_url = url or None
		path = (self.careers_job_path or "").strip()
		self.careers_job_path = ("/" + path.lstrip("/")) if path else None
		self.referral_parameter = (self.referral_parameter or "").strip() or None
