<script setup lang="ts">
import { computed } from "vue";
import { useCachedCall } from "../data/call";
import { boot, canRead } from "../data/boot";
import { DocType } from "../constants";
import type { Person } from "../data/people";

/**
 * Warns when an Interview Type's panel and the members of its booking page (a Frappe Appointment group) are not the same people. A booking invites only the group's
 * members, and free times count only its mandatory ones. Shows nothing when they match,
 * or when the type has no booking page. Either a saved `interviewType`, or the
 * `interviewers` and `schedulerLink` of a form being edited.
 */
const props = defineProps<{
	interviewType?: string | null;
	schedulerLink?: string | null;
	interviewers?: string[];
}>();

// Without frappe_appointment there are no booking pages; without Interview Type read the
// server refuses. Either way nothing is asked.
const usable = boot.frappeAppointment && canRead(DocType.INTERVIEW_TYPE);

type Check = {
	group: string;
	not_in_group: string[];
	not_mandatory: string[];
	not_on_panel: string[];
	people: Record<string, Person>;
};

const check = useCachedCall<Check | null>(
	"next_hire.api.calendar.get_booking_panel_check",
	() =>
		props.interviewType
			? { interview_type: props.interviewType }
			: {
					scheduler_link: props.schedulerLink,
					interviewers: JSON.stringify(props.interviewers ?? []),
			  },
	() => usable && Boolean(props.interviewType || props.schedulerLink)
);

function names(users: string[]): string {
	return users.map((user) => check.data?.people[user]?.full_name ?? user).join(", ");
}

const lines = computed(() => {
	const data = check.data;
	if (!data) return [];
	return [
		data.not_in_group.length &&
			`${names(
				data.not_in_group
			)}: on the panel, not in the booking page, so a booking does not invite them.`,
		data.not_mandatory.length &&
			`${names(
				data.not_mandatory
			)}: not mandatory in the booking page, so their calendar is not checked for free times.`,
		data.not_on_panel.length &&
			`${names(
				data.not_on_panel
			)}: in the booking page, not on the panel, so they are invited but owe no feedback.`,
	].filter((line): line is string => Boolean(line));
});
</script>

<template>
	<div
		v-if="(interviewType || schedulerLink) && lines.length"
		class="flex flex-col gap-1 rounded-4 bg-surface-amber-1 px-3 py-2 text-p-sm text-ink-amber-8"
		role="note"
	>
		<span class="font-medium">
			The panel and the "{{ check.data?.group }}" booking page differ
		</span>
		<span v-for="line in lines" :key="line">{{ line }}</span>
	</div>
</template>
