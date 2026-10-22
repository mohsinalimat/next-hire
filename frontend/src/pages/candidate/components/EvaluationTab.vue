<script setup lang="ts">
import { computed } from "vue";
import { Avatar, Badge, Tooltip } from "frappe-ui";
import EmptyState from "../../../components/state/EmptyState.vue";
import AvatarRow from "./AvatarRow.vue";
import FeedbackCard from "./FeedbackCard.vue";
import { InterviewStatus } from "../../../constants";
import type { Person } from "../../../data/people";
import type { Feedback, Interviews } from "../utils/api";

const props = defineProps<{
	interviews: Interviews | null;
	loading: boolean;
}>();

const SCALE = [1, 2, 3, 4, 5];
// Scores this far apart on one skill count as a disagreement.
const SPREAD = 2;

const rows = computed(() => props.interviews?.interviews ?? []);
const feedback = computed(() =>
	rows.value.flatMap((interview) =>
		interview.feedback.map((item) => ({ ...item, interview: interview.title }))
	)
);

function average(values: number[]): number | null {
	if (!values.length) return null;
	return Math.round((values.reduce((sum, value) => sum + value, 0) / values.length) * 10) / 10;
}

const overall = computed(() =>
	average(
		feedback.value.map((item) => item.rating).filter((value): value is number => value != null)
	)
);

const results = computed(() => {
	const cleared = feedback.value.filter(
		(item) => item.result === InterviewStatus.CLEARED
	).length;
	const rejected = feedback.value.filter(
		(item) => item.result === InterviewStatus.REJECTED
	).length;
	const total = cleared + rejected;
	if (!total) return null;
	const label =
		cleared > rejected ? "Most cleared" : rejected > cleared ? "Most rejected" : "Split";
	const theme = cleared > rejected ? "green" : rejected > cleared ? "red" : "amber";
	return {
		label,
		theme: theme as "green" | "red" | "amber",
		text: `${cleared} of ${total} cleared, ${rejected} rejected`,
	};
});

const panel = computed(() => {
	const members = rows.value.flatMap((interview) => interview.panel);
	const submitted = members.filter((member) => member.submitted);
	const pending = members.filter((member) => !member.submitted);
	return { total: members.length, submitted, pending };
});

type SkillRow = {
	skill: string;
	scores: { person: Person; rating: number }[];
	average: number | null;
	note: string;
	disagree: boolean;
};
const skills = computed<SkillRow[]>(() => {
	const bySkill = new Map<string, { person: Person; rating: number }[]>();
	for (const item of feedback.value as (Feedback & { interview: string | null })[]) {
		for (const skill of item.skills) {
			if (skill.rating == null) continue;
			bySkill.set(skill.skill, [
				...(bySkill.get(skill.skill) ?? []),
				{ person: item.interviewer, rating: skill.rating },
			]);
		}
	}
	return [...bySkill].map(([skill, scores]) => {
		const ratings = scores.map((score) => score.rating);
		const low = Math.min(...ratings);
		const high = Math.max(...ratings);
		const disagree = high - low >= SPREAD;
		const range = low === high ? `${low}` : `${low} to ${high}`;
		return {
			skill,
			scores,
			average: average(ratings),
			disagree,
			note: `${disagree ? "Disagree" : "Close"} · scores ${range}`,
		};
	});
});

function inCell(row: SkillRow, cell: number) {
	return row.scores.filter(
		(score) => Math.min(Math.max(Math.round(score.rating), 1), 5) === cell
	);
}

const LOW_AVERAGE = 3.5;
</script>

<template>
	<div class="flex flex-col gap-6">
		<h2 class="text-lg font-medium text-ink-gray-9">Evaluation</h2>

		<div v-if="loading" class="h-28 rounded-4 bg-surface-gray-2 motion-safe:animate-pulse" />
		<p v-else-if="interviews && interviews.interviews === null" class="text-ink-gray-5">
			You cannot see this candidate's interviews.
		</p>
		<div
			v-else-if="!feedback.length && !panel.total"
			class="relative h-28 rounded-4 bg-surface-gray-1"
		>
			<EmptyState
				title="No feedback yet"
				description="Interview feedback shows here once the panel submits it."
			/>
		</div>

		<template v-else>
			<section
				class="grid grid-cols-[repeat(auto-fit,minmax(11.25rem,1fr))] divide-outline-gray-1 rounded-4 border border-outline-gray-1 max-sm:divide-y sm:divide-x"
			>
				<div class="flex flex-col gap-1.5 px-4 py-3.5">
					<span class="text-sm text-ink-gray-6">Overall score</span>
					<span class="text-3xl font-semibold tabular-nums text-ink-gray-9">
						{{ overall ?? "—" }}<span class="text-lg text-ink-gray-5">/5</span>
					</span>
					<span class="text-sm text-ink-gray-5">Average of the feedback ratings</span>
				</div>
				<div class="flex flex-col gap-1.5 px-4 py-3.5">
					<span class="text-sm text-ink-gray-6">Result</span>
					<template v-if="results">
						<Badge :theme="results.theme" :label="results.label" class="self-start" />
						<span class="text-p-sm text-ink-gray-6">{{ results.text }}</span>
					</template>
					<span v-else class="text-ink-gray-4">No result given yet</span>
				</div>
				<div class="flex flex-col gap-1.5 px-4 py-3.5">
					<span class="text-sm text-ink-gray-6">Panel feedback</span>
					<span class="text-2xl font-semibold tabular-nums text-ink-gray-9">
						{{ panel.submitted.length }} of {{ panel.total }}
					</span>
					<span
						class="text-sm"
						:class="panel.pending.length ? 'text-ink-amber-8' : 'text-ink-green-7'"
					>
						{{
							panel.pending.length
								? `${panel.pending.length} pending: ${panel.pending
										.map((member) => member.full_name)
										.join(", ")}`
								: "All feedback in"
						}}
					</span>
					<AvatarRow v-if="panel.submitted.length" :people="panel.submitted" />
				</div>
			</section>

			<section v-if="skills.length" class="flex flex-col gap-3">
				<h3 class="text-base font-medium text-ink-gray-9">How each person scored</h3>
				<div class="overflow-x-auto">
					<table class="w-full min-w-[42.5rem] border-separate border-spacing-y-1.5">
						<thead>
							<tr class="text-left text-xs text-ink-gray-5">
								<th class="font-normal">Skill</th>
								<th
									v-for="cell in SCALE"
									:key="cell"
									class="w-14 text-center font-normal"
								>
									{{ cell }}
								</th>
								<th class="w-20 text-right font-normal">Average</th>
							</tr>
						</thead>
						<tbody>
							<tr v-for="row in skills" :key="row.skill">
								<td class="pr-3">
									<span class="flex flex-col">
										<span class="text-base text-ink-gray-9">{{
											row.skill
										}}</span>
										<span
											class="text-xs"
											:class="
												row.disagree
													? 'text-ink-orange-7'
													: 'text-ink-gray-5'
											"
											>{{ row.note }}</span
										>
									</span>
								</td>
								<td
									v-for="cell in SCALE"
									:key="cell"
									class="h-9 border-y border-outline-gray-2 bg-surface-gray-1 text-center"
									:class="
										cell === 5
											? 'rounded-r-4 border-r'
											: cell === 1
											? 'rounded-l-4 border-l'
											: ''
									"
								>
									<span class="inline-flex -space-x-1.5">
										<Tooltip
											v-for="score in inCell(row, cell)"
											:key="score.person.user"
											:text="`${score.person.full_name}: ${score.rating}`"
										>
											<Avatar
												:label="score.person.full_name"
												:image="score.person.image ?? undefined"
												size="sm"
												class="ring-2 ring-[var(--surface-gray-1)]"
											/>
										</Tooltip>
									</span>
								</td>
								<td class="text-right">
									<span
										class="text-lg font-medium tabular-nums"
										:class="
											row.average != null && row.average < LOW_AVERAGE
												? 'text-ink-orange-7'
												: 'text-ink-gray-9'
										"
										>{{ row.average ?? "—" }}</span
									>
									<span class="block text-xs text-ink-gray-5">out of 5</span>
								</td>
							</tr>
						</tbody>
					</table>
				</div>
			</section>

			<section class="flex flex-col gap-3">
				<h3 class="text-base font-medium text-ink-gray-9">Individual evaluations</h3>
				<FeedbackCard
					v-for="(item, index) in feedback"
					:key="item.name"
					:feedback="item"
					:interview="item.interview"
					:open="index === 0"
				/>
				<p v-if="!feedback.length" class="text-ink-gray-5">No feedback you can see yet.</p>
			</section>
		</template>
	</div>
</template>
