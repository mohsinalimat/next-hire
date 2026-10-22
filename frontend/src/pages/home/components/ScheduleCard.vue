<script setup lang="ts">
import { computed } from "vue";
import { Avatar, Button, TabButtons } from "frappe-ui";
import DataState from "../../../components/state/DataState.vue";
import SkeletonList from "../../../components/skeleton/SkeletonList.vue";
import AvatarStack from "../../../components/AvatarStack.vue";
import MiniCalendar from "./MiniCalendar.vue";
import { useQueryState } from "../../../data/query";
import { useHomeCall, type Interviews, type OutOfOffice } from "../utils/api";
import { DocType } from "../../../constants";
import { canRead } from "../../../data/boot";
import { candidateRoute } from "../../../data/candidates";
import { deskUrl } from "../../../data/desk";
import { isoDate, longDate, plural, timeRange } from "../../../data/format";

// The colored bar of a row follows the interview type, so one round keeps one color.
const ROUND_COLORS = [
	"bg-surface-cyan-7",
	"bg-surface-amber-6",
	"bg-surface-red-7",
	"bg-surface-violet-6",
	"bg-surface-green-7",
	"bg-surface-blue-7",
];
const MAX_PANEL_AVATARS = 3;

// "day" is a day picked on the calendar. It has no tab. Both live in the URL.
const when = useQueryState<"today" | "week" | "past" | "day">("schedule", "today", [
	"today",
	"week",
	"past",
	"day",
]);
const day = useQueryState("day");
const tabs = [
	{ label: "Today", value: "today" },
	{ label: "This week", value: "week" },
	{ label: "Past events", value: "past" },
];
const empty = {
	today: {
		title: "No interviews today",
		description: "Interviews scheduled for today will show here.",
	},
	week: {
		title: "No interviews this week",
		description: "Interviews from Monday to Sunday will show here.",
	},
	past: {
		title: "No past interviews",
		description: "Interviews that took place will show here.",
	},
	day: {
		title: "No interviews on this day",
		description: "Pick another day, or go back to Today.",
	},
};

const interviews = useHomeCall<Interviews>("get_interviews", () =>
	when.value === "day" ? { when: "day", day: day.value } : { when: when.value }
);
const showOutOfOffice = canRead(DocType.LEAVE_APPLICATION);
const showFeedback = canRead(DocType.JOB_APPLICANT);

/** The candidate's Evaluation tab, where the panel's feedback is. */
function feedbackRoute(applicant: string) {
	return { ...candidateRoute(applicant), query: { tab: "evaluation" } };
}
const outOfOffice = showOutOfOffice ? useHomeCall<OutOfOffice>("get_out_of_office") : null;

const today = isoDate(new Date());
const title = computed(() => longDate(when.value === "day" ? day.value : today));

const selectedDay = computed({
	get: () => (when.value === "day" ? day.value : today),
	set: (value: string) => {
		if (value === today) {
			when.value = "today";
		} else {
			day.value = value;
			when.value = "day";
		}
	},
});

function roundColor(type: string | null): string {
	const text = type ?? "";
	let hash = 0;
	for (const char of text) hash = (hash * 31 + char.charCodeAt(0)) >>> 0;
	return ROUND_COLORS[hash % ROUND_COLORS.length];
}

const nextName = computed(() => {
	if (when.value !== "today") return null;
	const now = new Date().toTimeString().slice(0, 5);
	return interviews.data?.rows.find((row) => !row.to_time || row.to_time >= now)?.name ?? null;
});
</script>

<template>
	<section
		class="flex flex-wrap overflow-hidden rounded-4 border border-outline-gray-1 bg-surface-elevation-2 lg:h-96"
		:style="{ '--nh-card-bg': 'var(--surface-elevation-2)' }"
	>
		<div class="flex min-w-0 flex-[999_1_30rem] flex-col pb-2 pl-3.5 pr-3 pt-3 lg:h-full">
			<div class="mb-2.5 flex flex-wrap items-center justify-between gap-3">
				<h2 class="text-md font-semibold text-ink-gray-9">{{ title }}</h2>
				<TabButtons v-model="when" :options="tabs" />
			</div>

			<DataState
				:loading="interviews.pending"
				:refreshing="interviews.refreshing"
				:error="interviews.error?.message"
				:empty="!interviews.data?.rows.length"
				:title="empty[when].title"
				:description="empty[when].description"
			>
				<template #skeleton><SkeletonList :rows="3" lead="avatar" /></template>
				<div class="flex min-h-0 flex-1 flex-col overflow-y-auto max-lg:max-h-96">
					<!-- The row opens the interview in Desk through a link under its content.
					     The Feedback button sits above that link. -->
					<div
						v-for="row in interviews.data?.rows"
						:key="row.name"
						class="relative flex gap-3 rounded-4 px-3 py-2.5 hover:bg-surface-gray-1"
						:class="
							row.name === nextName
								? 'bg-surface-gray-1'
								: 'rounded-none border-b border-outline-gray-1'
						"
					>
						<a
							:href="deskUrl(DocType.INTERVIEW, row.name)"
							target="_blank"
							rel="noopener"
							class="absolute inset-0 rounded-4"
							:aria-label="`Open the interview with ${row.applicant_name}`"
						/>
						<span
							class="w-0.5 shrink-0 self-stretch rounded-full"
							:class="roundColor(row.interview_type)"
						/>
						<span class="flex min-w-0 grow flex-col gap-1.5">
							<span class="flex items-center gap-2.5">
								<Avatar :label="row.applicant_name" size="lg" />
								<span class="flex min-w-0 grow flex-col gap-1">
									<span class="truncate text-base font-medium text-ink-gray-9">{{
										row.applicant_name
									}}</span>
									<span class="truncate text-sm text-ink-gray-7">
										{{
											[row.interview_type, row.job_title]
												.filter(Boolean)
												.join(", ")
										}}
									</span>
								</span>
								<AvatarStack
									:people="
										row.interviewers.map((person) => ({
											key: person.user,
											name: person.full_name,
											image: person.image,
											accepted: person.accepted,
										}))
									"
									:max="MAX_PANEL_AVATARS"
									class="relative"
								/>
								<Button
									v-if="showFeedback && row.job_applicant"
									class="relative"
									label="Feedback"
									icon-left="lucide-message-square-text"
									:route="feedbackRoute(row.job_applicant)"
								/>
							</span>
							<span class="text-sm text-ink-gray-5">
								{{ row.date ? longDate(row.date) : "No date" }}
								<template v-if="row.from_time">
									· {{ timeRange(row.from_time, row.to_time) }}</template
								>
							</span>
						</span>
					</div>
				</div>
			</DataState>

			<div
				v-if="outOfOffice?.data?.total"
				class="mt-2 flex shrink-0 items-center justify-between border-t border-outline-gray-1 px-1 pb-1 pt-2.5"
			>
				<span class="text-base text-ink-gray-8">
					{{ plural(outOfOffice.data.total, "interviewer") }}
					<span class="text-ink-gray-6">out of office today</span>
				</span>
				<AvatarStack
					:people="
						outOfOffice.data.people.map((person) => ({
							key: person.employee,
							name: person.name,
						}))
					"
					:total="outOfOffice.data.total"
					size="md"
				/>
			</div>
		</div>

		<div
			class="flex max-w-full flex-[1_1_18.75rem] flex-col gap-1.5 border-s border-outline-gray-1 px-3.5 py-3 lg:h-full"
		>
			<MiniCalendar v-model="selectedDay" />
			<div class="min-h-3 grow" />
			<Button
				class="w-full"
				theme="green"
				variant="subtle"
				icon-left="lucide-calendar"
				label="Open calendar"
				:route="{ name: 'Calendar' }"
			/>
		</div>
	</section>
</template>
