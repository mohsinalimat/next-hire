<script setup lang="ts">
import { computed } from "vue";
import { Avatar, Badge, Button } from "frappe-ui";
import StatusBadge from "../../../components/StatusBadge.vue";
import EmptyState from "../../../components/state/EmptyState.vue";
import AvatarRow from "./AvatarRow.vue";
import FeedbackCard from "./FeedbackCard.vue";
import { DocType, InterviewStatus } from "../../../constants";
import { canWrite } from "../../../data/boot";
import { CANDIDATE_REPLY_BADGES, interviewRoute, scheduleRoute } from "../../../data/interviews";
import { daysAgo, parseDate, shortDate, timeRange } from "../../../data/format";
import { useQueryState } from "../../../data/query";
import type { Interview, Interviews } from "../utils/api";

const props = defineProps<{
	name: string;
	interviews: Interviews | null;
	loading: boolean;
}>();

const rows = computed(() => props.interviews?.interviews ?? []);
// Oldest first, as a schedule reads. Interviews without a date go last.
const schedule = computed(() =>
	[...rows.value].sort((a, b) =>
		`${a.date ?? "9999"} ${a.from_time ?? ""}`.localeCompare(
			`${b.date ?? "9999"} ${b.from_time ?? ""}`
		)
	)
);

const selectedName = useQueryState("interview");
const selected = computed<Interview | null>(
	() => rows.value.find((row) => row.name === selectedName.value) ?? rows.value[0] ?? null
);

const scheduleTo = computed(() => scheduleRoute(props.name));
const canSchedule = canWrite(DocType.INTERVIEW);
// Where a row opens. The Calendar lists only dated interviews that are not cancelled:
// an undated one opens Schedule interview (for users who can schedule), a cancelled
// one has nowhere to open.
function rowRoute(interview: Interview) {
	if (interview.status === InterviewStatus.CANCELLED) return null;
	if (!interview.date) return canSchedule ? scheduleTo.value : null;
	return interviewRoute(interview.name, interview.date);
}

function tile(interview: Interview) {
	if (!interview.date) return null;
	const date = parseDate(interview.date);
	return {
		month: date.toLocaleDateString(undefined, { month: "short" }).toUpperCase(),
		day: String(date.getDate()).padStart(2, "0"),
		past: daysAgo(interview.date) > 0,
	};
}

function when(interview: Interview): string {
	if (!interview.date) return "No date set";
	const weekday = parseDate(interview.date).toLocaleDateString(undefined, { weekday: "short" });
	const days = -daysAgo(interview.date);
	const relative = days === 0 ? "Today" : days === 1 ? "Tomorrow" : "";
	return [weekday, timeRange(interview.from_time, interview.to_time), relative]
		.filter(Boolean)
		.join(" · ");
}

function progress(interview: Interview): string {
	const done = interview.panel.filter((member) => member.submitted).length;
	if (!interview.panel.length) return `${interview.feedback.length} feedback`;
	return `${done} of ${interview.panel.length} feedback in`;
}

const pending = computed(() => selected.value?.panel.filter((member) => !member.submitted) ?? []);
</script>

<template>
	<div class="flex flex-col gap-6">
		<section class="flex flex-col gap-3">
			<div class="flex items-center justify-between gap-2">
				<h2 class="text-lg font-medium text-ink-gray-9">Schedule</h2>
				<Button
					v-if="canSchedule"
					icon-left="lucide-calendar-plus"
					label="Schedule interview"
					:route="scheduleTo"
				/>
			</div>

			<div v-if="loading" class="flex flex-col gap-2" aria-busy="true">
				<div
					v-for="i in 2"
					:key="i"
					class="h-16 rounded-4 bg-surface-gray-2 motion-safe:animate-pulse"
				/>
			</div>
			<p v-else-if="interviews && interviews.interviews === null" class="text-ink-gray-5">
				You cannot see this candidate's interviews.
			</p>
			<div v-else-if="!schedule.length" class="relative h-24 rounded-4 bg-surface-gray-1">
				<EmptyState
					title="No interviews yet"
					description="Interviews scheduled for this candidate show here."
				/>
			</div>
			<ul
				v-else
				class="flex flex-col divide-y divide-outline-gray-1 rounded-4 border border-outline-gray-1"
			>
				<li
					v-for="interview in schedule"
					:key="interview.name"
					class="relative flex items-center gap-3 px-3 py-2.5 hover:bg-surface-gray-1"
				>
					<RouterLink
						v-if="rowRoute(interview)"
						:to="rowRoute(interview)!"
						class="absolute inset-0"
						:aria-label="
							interview.date
								? `Open ${interview.title || 'interview'} on the calendar`
								: `Schedule ${interview.title || 'the interview'}`
						"
					/>
					<span
						class="flex h-11 w-10 shrink-0 flex-col items-center justify-center rounded-4 border border-outline-gray-2 bg-surface-base"
						aria-hidden="true"
					>
						<template v-if="tile(interview)">
							<span
								class="text-2xs font-medium"
								:class="
									tile(interview)!.past ? 'text-ink-gray-5' : 'text-ink-red-5'
								"
								>{{ tile(interview)!.month }}</span
							>
							<span
								class="text-xl font-semibold"
								:class="
									tile(interview)!.past ? 'text-ink-gray-6' : 'text-ink-gray-9'
								"
								>{{ tile(interview)!.day }}</span
							>
						</template>
						<span v-else class="lucide-calendar-x size-4 text-ink-gray-4" />
					</span>
					<span class="flex min-w-0 flex-1 flex-col gap-0.5">
						<span class="truncate text-base text-ink-gray-9">
							{{ interview.title || "Interview" }}
							<span class="text-xs text-ink-gray-5"
								>· {{ progress(interview) }}</span
							>
						</span>
						<span class="text-sm text-ink-gray-6">{{ when(interview) }}</span>
					</span>
					<AvatarRow
						v-if="interview.panel.length"
						:people="interview.panel"
						class="max-w-56 max-sm:hidden"
					/>
					<Badge
						v-if="interview.upcoming && interview.candidate_reply"
						class="max-sm:hidden"
						:theme="CANDIDATE_REPLY_BADGES[interview.candidate_reply].theme"
						:label="`Candidate · ${
							CANDIDATE_REPLY_BADGES[interview.candidate_reply].label
						}`"
					/>
					<StatusBadge :doctype="DocType.INTERVIEW" :status="interview.status" />
				</li>
			</ul>
		</section>

		<section v-if="rows.length" class="flex flex-col gap-3">
			<h2 class="text-lg font-medium text-ink-gray-9">Every interview at a glance</h2>
			<div class="grid grid-cols-[repeat(auto-fill,minmax(10rem,1fr))] gap-2.5">
				<button
					v-for="interview in schedule"
					:key="interview.name"
					type="button"
					class="flex min-h-36 flex-col gap-1.5 rounded-4 border p-3 text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-outline-gray-3"
					:class="
						selected?.name === interview.name
							? 'border-outline-gray-5 bg-surface-base shadow-sm'
							: 'border-outline-gray-1 hover:border-outline-gray-2'
					"
					:aria-pressed="selected?.name === interview.name"
					@click="selectedName = interview.name"
				>
					<span class="text-xs text-ink-gray-5">{{
						interview.date ? shortDate(interview.date) : "No date"
					}}</span>
					<span class="line-clamp-2 text-base font-medium text-ink-gray-9">{{
						interview.title || "Interview"
					}}</span>
					<AvatarRow v-if="interview.panel.length" :people="interview.panel" />
					<span class="mt-auto flex items-center gap-1.5 text-sm text-ink-gray-6">
						<StatusBadge :doctype="DocType.INTERVIEW" :status="interview.status" />
						<span v-if="interview.rating" class="tabular-nums"
							>{{ interview.rating }}/5</span
						>
					</span>
				</button>
			</div>
		</section>

		<section v-if="selected" class="flex flex-col gap-3">
			<div class="flex flex-wrap items-baseline justify-between gap-2">
				<h3 class="text-base text-ink-gray-6">
					<span class="font-medium text-ink-gray-9">{{
						selected.title || "Interview"
					}}</span>
					· {{ selected.date ? shortDate(selected.date) : "No date" }}
				</h3>
				<span v-if="selected.rating" class="text-sm text-ink-gray-6">
					Average
					<span class="font-medium text-ink-gray-9">{{ selected.rating }}</span> / 5
				</span>
			</div>

			<FeedbackCard
				v-for="feedback in selected.feedback"
				:key="feedback.name"
				:feedback="feedback"
			/>

			<div
				v-for="member in pending"
				:key="member.user"
				class="flex items-center gap-3 rounded-4 border border-outline-amber-2 bg-surface-amber-1 px-3 py-2.5"
			>
				<Avatar :label="member.full_name" :image="member.image ?? undefined" size="md" />
				<span class="flex min-w-0 flex-1 flex-col">
					<span class="truncate text-base text-ink-gray-9">{{ member.full_name }}</span>
					<span class="text-sm text-ink-gray-5">On the panel</span>
				</span>
				<Badge theme="amber" label="Not submitted" />
			</div>

			<p v-if="!selected.feedback.length && !pending.length" class="text-ink-gray-5">
				No feedback yet{{ selected.panel.length ? "" : ", and no panel is set" }}.
			</p>
			<p
				v-else-if="
					selected.panel.some((member) => member.submitted) && !selected.feedback.length
				"
				class="text-sm text-ink-gray-5"
			>
				Feedback was submitted, but you can only see your own.
			</p>
		</section>
	</div>
</template>
