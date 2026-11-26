import { reactive, ref, watch } from "vue";
import { toast } from "frappe-ui";
import { DocType } from "../../../constants";
import { boot, canWrite } from "../../../data/boot";
import { isoDate } from "../../../data/format";
import { showError } from "../../../data/notify";
import type { Interview, Interviews, PanelMember, Reminders } from "./api";
import { remindFeedback } from "./evaluation";

/**
 * Send reminder and the reminders already sent, for the Interview and Evaluation tabs:
 * the HRMS feedback reminder email, once a day per person. It emails someone, so it
 * asks first (`ConfirmSend`), as Home's Remind does. A reminder sent here counts at once,
 * until the interviews load again.
 */
export function useFeedbackReminders(interviews: () => Interviews | null) {
  const canRemind = boot.hrStaff && canWrite(DocType.INTERVIEW);
  const sent = reactive(new Map<string, Reminders>());
  watch(interviews, () => sent.clear());

  const remindOpen = ref(false);
  const remindRow = ref<{ interview: Interview; member: PanelMember } | null>(
    null
  );
  const readOpen = ref(false);
  const reading = ref<string | null>(null);

  function key(interview: Interview, member: PanelMember): string {
    return `${interview.name}|${member.user}`;
  }
  function remindersOf(
    interview: Interview,
    member: PanelMember
  ): Reminders | null {
    return sent.get(key(interview, member)) ?? member.reminders;
  }
  function remindedToday(interview: Interview, member: PanelMember): boolean {
    return Boolean(remindersOf(interview, member)?.recent);
  }
  function askRemind(interview: Interview, member: PanelMember) {
    remindRow.value = { interview, member };
    remindOpen.value = true;
  }
  async function remind(): Promise<boolean> {
    const row = remindRow.value;
    if (!row) return false;
    try {
      const { email } = await remindFeedback(
        row.interview.name,
        row.member.user
      );
      const before = remindersOf(row.interview, row.member);
      sent.set(key(row.interview, row.member), {
        count: (before?.count ?? 0) + 1,
        last: isoDate(new Date()),
        email,
        recent: true,
      });
      toast.success(`Reminder sent to ${row.member.full_name}`);
      return true;
    } catch (error) {
      showError(error, "Could not send the reminder");
      return false;
    }
  }
  function readReminder(reminders: Reminders) {
    reading.value = reminders.email;
    readOpen.value = true;
  }

  return {
    canRemind,
    remindOpen,
    remindRow,
    readOpen,
    reading,
    remindersOf,
    remindedToday,
    askRemind,
    remind,
    readReminder,
  };
}
