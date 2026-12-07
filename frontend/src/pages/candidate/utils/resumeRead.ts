import { reactive } from "vue";
import { toast } from "frappe-ui";
import { API, getCall, refreshAll } from "../../../data/call";
import { showError } from "../../../data/notify";

// Read resume again runs in the background (the read, then an AI answer when its
// inputs changed). The page asks every POLL_MS whether it is done, then reloads what
// is on screen, so the new skills and score show without a Refresh. It stops asking
// after MAX_WAIT_MS; the server forgets the read after 10 minutes anyway.
const POLL_MS = 4000;
const MAX_WAIT_MS = 5 * 60 * 1000;
const GET_READING = API + "next_hire.resume.get_reading";

/** Candidates whose resume is being read again, while this app waits for it. */
export const readingResumes = reactive(new Set<string>());

/** Wait for the candidate's Read resume again to finish, then reload the page's data. */
export function waitForResume(name: string): void {
  if (readingResumes.has(name)) return;
  readingResumes.add(name);
  const until = Date.now() + MAX_WAIT_MS;
  async function poll() {
    try {
      const reading = await getCall<boolean>(GET_READING, { name });
      if (reading && Date.now() < until) {
        window.setTimeout(poll, POLL_MS);
        return;
      }
      readingResumes.delete(name);
      if (reading) {
        toast.warning(
          "The resume is still being read. Refresh the page later to see the match."
        );
        return;
      }
      refreshAll();
      toast.success("Resume read again. The skills and match are up to date.");
    } catch (error) {
      readingResumes.delete(name);
      showError(error, "Could not check the resume read");
    }
  }
  window.setTimeout(poll, POLL_MS);
}
