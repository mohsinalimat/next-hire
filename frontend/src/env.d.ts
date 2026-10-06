interface Window {
  /**
   * The logged-in user, from the boot data in `www/next_hire.py`. Only a
   * production build has boot data. The dev server serves the page without
   * Frappe.
   */
  user?: string
}
