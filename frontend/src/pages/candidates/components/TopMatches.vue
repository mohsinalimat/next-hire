<script setup lang="ts">
import { computed } from "vue";
import { Button, Tooltip } from "frappe-ui";
import InfoTip from "../../../components/InfoTip.vue";
import { useRouter } from "vue-router";
import JobMenu from "./JobMenu.vue";
import UserAvatar from "../../../components/UserAvatar.vue";
import {
	candidateRoute,
	candidateSubtitle,
	matchTier,
	useCandidatesCall,
	type Candidate,
} from "../../../data/candidates";
import { relativeTime } from "../../../data/format";
import { useQueryState } from "../../../data/query";
import { isPhone } from "../../../data/screen";

const job = defineModel<string>("job", { required: true });
const emit = defineEmits<{ seeAll: [job: string] }>();
const router = useRouter();

type TopMatch = Pick<
	Candidate,
	"name" | "applicant_name" | "designation" | "current_title" | "current_company"
> & {
	score: number;
	skills_matched: string[];
	skills_total: number;
	reason: string | null;
	check: boolean;
};
type TopMatches = {
	enabled: boolean;
	job: string | null;
	title: string | null;
	total: number;
	updated: string | null;
	rows: TopMatch[];
};

const top = useQueryState<"" | "0" | "1">("top", "", ["", "0", "1"]);
const hidden = computed(() => top.value === "0" || (isPhone.value && top.value !== "1"));
function toggle() {
	if (hidden.value) top.value = isPhone.value ? "1" : "";
	else top.value = "0";
}
const ownJob = useQueryState("top_job");
const shownJob = computed({
	get: () => job.value || ownJob.value,
	set: (value: string) => {
		if (job.value) job.value = value;
		else ownJob.value = value;
	},
});

const matches = useCandidatesCall<TopMatches>("get_top_matches", () => ({
	job: shownJob.value || undefined,
}));

defineExpose({ reload: () => matches.reload() });

const pickerJob = computed({
	get: () => ownJob.value || matches.data?.job || "",
	set: (value: string) => (ownJob.value = value),
});

const CIRCLE = 2 * Math.PI * 15;
const COLORS = {
	green: { arc: "var(--surface-green-6)", text: "text-ink-green-7" },
	blue: { arc: "var(--surface-blue-6)", text: "text-ink-blue-7" },
	amber: { arc: "var(--surface-amber-6)", text: "text-ink-amber-8" },
	gray: { arc: "var(--surface-gray-6)", text: "text-ink-gray-6" },
};
function ring(score: number) {
	const value = Math.min(Math.max(score, 0), 100);
	return {
		percent: Math.round(value),
		dash: `${((value / 100) * CIRCLE).toFixed(1)} ${CIRCLE.toFixed(1)}`,
		...COLORS[matchTier(value)],
	};
}

function fit(row: TopMatch): string | null {
	if (!row.skills_total) return null;
	const have = row.skills_matched.length;
	return `${have}/${row.skills_total} skills${
		have ? ` · ${row.skills_matched.join(", ")}` : ""
	}`;
}

const sub = computed(() => {
	const data = matches.data;
	if (!data?.job) return "No scored candidates on an open job yet";
	return `Ranked on the match score · ${
		data.updated
			? `updated ${relativeTime(data.updated).toLowerCase()}`
			: "waiting for the first AI assessment"
	}`;
});
</script>

<template>
	<section
		v-if="matches.data?.enabled && (hidden || matches.data.job)"
		aria-labelledby="top-matches"
		class="mx-5 mb-4 flex shrink-0 flex-col rounded-6 border border-outline-gray-1 bg-surface-base"
	>
		<div class="flex flex-wrap items-center gap-2.5 px-3.5 py-2">
			<span
				class="flex size-6 shrink-0 items-center justify-center rounded-4 bg-surface-violet-2 text-ink-violet-7"
				aria-hidden="true"
			>
				<span class="lucide-sparkles size-4" />
			</span>
			<div class="flex min-w-0 flex-col gap-px">
				<div class="flex flex-wrap items-center gap-1.5">
					<h2 id="top-matches" class="text-lg font-medium text-ink-gray-9">
						Top matches for
					</h2>
					<span
						v-if="job && matches.data?.title"
						class="text-lg font-medium text-ink-gray-9"
						>{{ matches.data.title }}</span
					>
					<JobMenu v-else v-model="pickerJob" :all="false" />
				</div>
				<span v-if="!hidden" class="text-sm text-ink-gray-5">{{ sub }}</span>
			</div>
			<span class="flex-1" />
			<Button
				v-if="!hidden && matches.data?.job && matches.data.total"
				variant="ghost"
				icon-right="lucide-arrow-down"
				:label="`See all ${matches.data.total} ranked`"
				@click="emit('seeAll', matches.data.job)"
			/>
			<Button variant="ghost" :label="hidden ? 'Show' : 'Hide'" @click="toggle" />
		</div>

		<div
			v-if="!hidden && matches.data"
			class="grid grid-cols-1 gap-2 px-3.5 pb-3 sm:grid-cols-2 lg:grid-cols-4"
		>
			<template v-if="matches.pending && !matches.data.rows.length">
				<span
					v-for="n in 4"
					:key="n"
					class="h-16 rounded-6 bg-surface-gray-1 motion-safe:animate-pulse"
					aria-hidden="true"
				/>
			</template>
			<p v-else-if="!matches.data.rows.length" class="col-span-full text-sm text-ink-gray-5">
				No scored candidates yet. Scores come in the background once resumes are read.
			</p>
			<button
				v-for="row in matches.data.rows"
				:key="row.name"
				type="button"
				class="flex min-w-0 flex-col gap-1.5 rounded-6 bg-surface-gray-1 px-3 py-2.5 text-left transition-colors hover:bg-surface-gray-2 focus-visible:ring-2 focus-visible:ring-outline-gray-3"
				@click="router.push(candidateRoute(row.name))"
			>
				<span class="flex min-w-0 items-center gap-2">
					<UserAvatar :label="row.applicant_name" />
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="flex min-w-0 items-center gap-1">
							<span class="truncate text-sm font-medium text-ink-gray-9">{{
								row.applicant_name
							}}</span>
							<!-- The AI assessment's reason, on the "?". -->
							<span v-if="row.reason" class="flex" @click.stop>
								<InfoTip :text="row.reason" />
							</span>
						</span>
						<span class="truncate text-xs text-ink-gray-5">{{
							candidateSubtitle(row) ?? "—"
						}}</span>
					</span>
					<span
						class="relative size-[30px] shrink-0"
						role="img"
						:aria-label="`${ring(row.score).percent}% match`"
					>
						<svg viewBox="0 0 36 36" class="size-[30px] -rotate-90" aria-hidden="true">
							<circle
								cx="18"
								cy="18"
								r="15"
								fill="none"
								stroke="var(--surface-gray-3)"
								stroke-width="2"
							/>
							<circle
								cx="18"
								cy="18"
								r="15"
								fill="none"
								:stroke="ring(row.score).arc"
								stroke-width="2"
								stroke-linecap="round"
								:stroke-dasharray="ring(row.score).dash"
							/>
						</svg>
						<span
							class="absolute inset-0 flex items-center justify-center text-2xs font-medium tabular-nums"
							:class="ring(row.score).text"
							aria-hidden="true"
							>{{ ring(row.score).percent }}</span
						>
					</span>
				</span>
				<Tooltip
					v-if="row.check"
					text="Hidden text in the resume, or words aimed at an AI"
				>
					<span class="flex cursor-help items-center gap-1 text-xs text-ink-red-6">
						<span class="lucide-triangle-alert size-3 shrink-0" aria-hidden="true" />
						Check this one
					</span>
				</Tooltip>
				<span
					v-if="fit(row)"
					class="flex min-w-0 items-center gap-1 text-xs"
					:class="
						row.skills_matched.length === row.skills_total
							? 'text-ink-green-7'
							: 'text-ink-gray-6'
					"
				>
					<span class="lucide-check size-3 shrink-0" aria-hidden="true" />
					<span class="truncate">{{ fit(row) }}</span>
				</span>
				<span v-else-if="row.reason" class="truncate text-xs text-ink-gray-6">{{
					row.reason
				}}</span>
			</button>
		</div>
	</section>
</template>
