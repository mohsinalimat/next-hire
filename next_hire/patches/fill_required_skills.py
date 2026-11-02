from next_hire.setup import fill_required_skills


def execute():
	"""Jobs matched candidates on their designation's skills; they now match on their own
	required skills. Each job without required skills gets its designation's, so the
	scores stay the same. A patch, so it runs once: a job whose skills HR removes later
	stays without skills. A new install runs the same fill from `after_install`."""
	fill_required_skills()
