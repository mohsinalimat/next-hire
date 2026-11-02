from next_hire.resume import enqueue_rematch_all
from next_hire.setup import fill_required_skills


def execute():
	"""Jobs matched candidates on their designation's skills; they now match on their own
	required skills. Each job without required skills gets its designation's, then every
	job's candidates are matched again in the background, so no score stays based on a
	candidate's own designation. A patch, so it runs once: a job whose skills HR removes
	later stays without skills. A new install does the same from `after_install`."""
	fill_required_skills()
	enqueue_rematch_all()
