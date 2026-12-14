<script setup lang="ts">
import { computed } from "vue";
import { Badge } from "frappe-ui";
import { NumberCard } from "frappe-ui/charts";
import AnalyticsHeader from "../../components/analytics/AnalyticsHeader.vue";
import MeterBar from "../../components/analytics/MeterBar.vue";
import SectionCard from "../../components/SectionCard.vue";
import InfoTip from "../../components/InfoTip.vue";
import DataState from "../../components/state/DataState.vue";
import SkeletonList from "../../components/skeleton/SkeletonList.vue";
import { useCachedCall } from "../../data/call";
import { jobRoute } from "../../data/jobs";
import { plural } from "../../data/format";
import {
	ANALYTICS_API,
	useAnalyticsFilters,
	type JobPipelineAnalytics,
} from "../../data/analytics";
import { downloadCsv } from "../../data/csv";

// The Analytics board "Job pipeline": how candidates move through every open job.
// `analytics.get_job_pipeline`.
const { period, department, hiringManager, params, periodLabel } = useAnalyticsFilters();
const data = useCachedCall<JobPipelineAnalytics>(
	ANALYTICS_API + "get_job_pipeline",
	() => params.value
);
const summary = computed(() => data.data?.summary);

const tiles = computed(() => {
	const s = summary.value;
	if (!s) return [];
	return [
		{
			title: "Open jobs",
			value: s.open_jobs,
			delta: s.new_jobs || null,
			caption: s.new_jobs ? "new this month" : "None new this month",
		},
		{
			title: "Active candidates",
			info: "Candidates of the open jobs who are not hired or rejected yet.",
			value: s.active,
			delta: s.applied || null,
			caption: s.applied
				? `applied, ${periodLabel.value}`
				: `None applied, ${periodLabel.value}`,
		},
		{
			title: "Avg. days open",
			info: "Days since each open job last opened (created, or set back to Open), averaged.",
			value: s.avg_days_open ?? 0,
			delta: null,
			caption: `Target ${s.days_open_target} days`,
		},
		{
			title: "Overdue candidates",
			info: "Candidates in a stage longer than its time limit, as the daily reminder counts them.",
			value: s.overdue,
			delta: null,
			caption: "Past their stage's time limit",
		},
		{
			title: "Offers out",
			info: "Job offers submitted in the period, not drafts or cancelled. Awaiting reply: no answer yet.",
			value: s.offers,
			delta: null,
			caption:
				s.offers == null
					? "Not available to you"
					: s.offers_awaiting
					? `${s.offers_awaiting} awaiting reply`
					: "None awaiting reply",
		},
	];
});

// Pipeline by stage: each stage's bar against the largest count.
const funnel = computed(() => data.data?.funnel ?? []);
const funnelMax = computed(() => Math.max(1, ...funnel.value.map((row) => row.count)));
const biggestDrop = computed(() => {
	let drop: { from: string; to: string; conversion: number } | null = null;
	funnel.value.forEach((row, index) => {
		if (!index || row.conversion == null) return;
		if (!drop || row.conversion < drop.conversion)
			drop = {
				from: funnel.value[index - 1].stage,
				to: row.stage,
				conversion: row.conversion,
			};
	});
	return drop as { from: string; to: string; conversion: number } | null;
});

// Days in stage against its time limit.
const times = computed(() => data.data?.stage_times ?? []);
const timesMax = computed(
	() =>
		Math.max(1, ...times.value.map((row) => Math.max(row.avg_days, row.time_limit ?? 0))) * 1.1
);
function overBy(row: { avg_days: number; time_limit: number | null }): number | null {
	return row.time_limit != null && row.avg_days > row.time_limit
		? Math.round((row.avg_days - row.time_limit) * 10) / 10
		: null;
}

// Pipeline by job.
const stages = computed(() => data.data?.stages ?? []);
const rows = computed(() => data.data?.rows ?? []);
const HEALTH = {
	stalled: { label: "Stalled", theme: "red" },
	at_risk: { label: "At risk", theme: "amber" },
	on_track: { label: "On track", theme: "green" },
} as const;
const totals = computed(() => ({
	applied: rows.value.reduce((sum, row) => sum + row.applied, 0),
	stages: Object.fromEntries(
		stages.value.map((stage) => [
			stage,
			rows.value.reduce((sum, row) => sum + (row.stages[stage] ?? 0), 0),
		])
	),
	hired: rows.value.reduce((sum, row) => sum + row.hired, 0),
	daysOpen: rows.value.length
		? Math.round(rows.value.reduce((sum, row) => sum + row.days_open, 0) / rows.value.length)
		: null,
	overdue: rows.value.reduce((sum, row) => sum + row.overdue, 0),
}));
function personName(user: string | null): string | null {
	return user ? data.data?.hiring_managers[user]?.full_name ?? user : null;
}

function exportCsv() {
	downloadCsv("job-pipeline.csv", [
		[
			"Job",
			"Department",
			"Applied",
			...stages.value,
			"Hired",
			"Days open",
			"Overdue",
			"Health",
		],
		...rows.value.map((row) => [
			row.title,
			row.department,
			row.applied,
			...stages.value.map((stage) => row.stages[stage] ?? null),
			row.hired,
			row.days_open,
			row.overdue || null,
			HEALTH[row.health].label,
		]),
	]);
}

const NUMBER = "px-2 py-2.5 text-right tabular-nums";
</script>

<template>
	<AnalyticsHeader
		v-model:period="period"
		v-model:department="department"
		v-model:hiring-manager="hiringManager"
		title="Job pipeline"
		:description="`How candidates move through every open job · ${periodLabel}`"
		:loading="data.fetching"
		:can-export="rows.length > 0"
		@export="exportCsv"
	/>
	<div class="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto px-5 pb-8 [&>*]:shrink-0">
		<p v-if="data.error && !data.data" class="py-10 text-center text-base text-ink-red-7">
			{{ data.error.message }}
		</p>

		<div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
			<template v-if="data.data">
				<NumberCard
					v-for="tile in tiles"
					:key="tile.title"
					:title="tile.title"
					:value="tile.value"
					:delta="tile.delta"
					:delta-caption="tile.caption"
				>
					<template v-if="tile.info" #title-suffix>
						<InfoTip :text="tile.info" />
					</template>
				</NumberCard>
			</template>
			<template v-else>
				<div
					v-for="index in 5"
					:key="index"
					class="h-24 animate-pulse rounded-4 bg-surface-gray-1"
				/>
			</template>
		</div>

		<div class="grid grid-cols-1 gap-4 xl:grid-cols-2">
			<SectionCard
				title="Pipeline by stage"
				info="Candidates who applied in the period and reached each stage: they entered it or are in it now. Reaching a later stage counts every stage before it."
				:subtitle="`All ${plural(
					summary?.open_jobs ?? 0,
					'open job'
				)} · candidates who reached each stage`"
			>
				<DataState
					:loading="data.pending"
					:refreshing="data.refreshing"
					:error="data.error?.message"
					:empty="!funnel.length || !funnel[0].count"
					title="No candidates"
					:description="`Nobody applied to the open jobs, ${periodLabel}.`"
				>
					<template #skeleton><SkeletonList :rows="6" lead="none" /></template>
					<div class="flex flex-col gap-1.5 text-sm">
						<div class="overflow-x-auto">
							<div class="flex min-w-[22rem] flex-col gap-1.5">
								<div
									class="grid grid-cols-[minmax(0,9rem)_minmax(0,1fr)_3.5rem] gap-3 text-xs text-ink-gray-5"
								>
									<span>Stage</span><span>Candidates</span
									><span class="flex items-center justify-end gap-1"
										>Conversion
										<InfoTip
											text="The share of the step before that reached this one."
									/></span>
								</div>
								<div
									v-for="row in funnel"
									:key="row.stage"
									class="grid grid-cols-[minmax(0,9rem)_minmax(0,1fr)_3.5rem] items-center gap-3"
								>
									<span class="truncate text-ink-gray-8">{{ row.stage }}</span>
									<span class="flex min-w-0 items-center gap-2">
										<span
											class="h-4 shrink-0 rounded-2 bg-surface-blue-6"
											:style="{ width: `${(row.count / funnelMax) * 85}%` }"
											aria-hidden="true"
										/>
										<span class="tabular-nums text-ink-gray-8">{{
											row.count
										}}</span>
									</span>
									<span class="text-right tabular-nums text-ink-gray-6">{{
										row.conversion == null ? "—" : `${row.conversion}%`
									}}</span>
								</div>
							</div>
						</div>
						<p
							v-if="biggestDrop"
							class="mt-2 flex items-center gap-1.5 border-t border-outline-gray-1 pt-2.5 text-xs text-ink-gray-6"
						>
							<span class="lucide-trending-down size-3.5" aria-hidden="true" />
							Biggest drop: {{ biggestDrop.from }} → {{ biggestDrop.to }}, only
							{{ biggestDrop.conversion }}% move on.
						</p>
					</div>
				</DataState>
			</SectionCard>

			<SectionCard
				title="Days in stage vs time limit"
				info="Average days from entering a stage to the next move, or to now for those still in it. The mark is the stage's time limit, averaged across the jobs."
				subtitle="Average days in each stage across open jobs"
			>
				<DataState
					:loading="data.pending"
					:refreshing="data.refreshing"
					:error="data.error?.message"
					:empty="!times.length"
					title="No stage moves yet"
					description="Days in each stage show once candidates move through the stages."
				>
					<template #skeleton><SkeletonList :rows="6" lead="none" /></template>
					<div class="overflow-x-auto">
						<div class="flex min-w-[24rem] flex-col gap-2.5 text-sm">
							<div class="flex items-center gap-4 text-xs text-ink-gray-6">
								<span class="flex items-center gap-1.5"
									><span class="size-2 rounded-full bg-surface-blue-6" /> Within
									limit</span
								>
								<span class="flex items-center gap-1.5"
									><span class="size-2 rounded-full bg-surface-red-6" /> Over
									limit</span
								>
								<span class="flex items-center gap-1.5"
									><span class="h-3 w-0.5 rounded-full bg-surface-gray-9" /> Time
									limit</span
								>
							</div>
							<div
								v-for="row in times"
								:key="row.stage"
								class="grid grid-cols-[minmax(0,9rem)_minmax(0,1fr)_7rem] items-center gap-3"
							>
								<span class="truncate text-ink-gray-8">{{ row.stage }}</span>
								<MeterBar
									:value="row.avg_days"
									:max="timesMax"
									:target="row.time_limit"
									:label="`${row.stage}: ${row.avg_days} days on average${
										row.time_limit ? `, limit ${row.time_limit}` : ''
									}`"
								/>
								<span class="flex items-baseline justify-end gap-1.5 tabular-nums">
									<span class="font-medium text-ink-gray-9"
										>{{ row.avg_days }}d</span
									>
									<span
										class="text-xs"
										:class="
											overBy(row) != null
												? 'text-ink-red-7'
												: 'text-ink-gray-5'
										"
										>{{
											overBy(row) != null
												? `+${overBy(row)}d over`
												: row.time_limit
												? "ok"
												: "no limit"
										}}</span
									>
								</span>
							</div>
						</div>
					</div>
				</DataState>
			</SectionCard>
		</div>

		<SectionCard
			title="Pipeline by job"
			info="Each open job: who applied in the period, and how many of them reached each of its stages. — means the job has no such stage."
			subtitle="Candidates who reached each stage · click a job to open it"
		>
			<DataState
				:loading="data.pending"
				:refreshing="data.refreshing"
				:error="data.error?.message"
				:empty="!rows.length"
				title="No open jobs"
				description="Open jobs that match the filters show here."
			>
				<template #skeleton><SkeletonList :rows="6" lead="none" /></template>
				<!-- Its own scroll box, so the header row stays at the top while the jobs scroll
				     (a sticky header sticks to the nearest box that scrolls). -->
				<div class="max-h-[min(36rem,70vh)] overflow-auto">
					<table class="w-full min-w-[60rem] text-sm">
						<thead
							class="sticky top-0 z-10 bg-[var(--nh-card-bg,var(--surface-base))] shadow-[inset_0_-1px_0_var(--outline-gray-1)]"
						>
							<tr class="border-b border-outline-gray-1 text-xs text-ink-gray-5">
								<th class="py-2 pe-3 text-left font-normal">Job</th>
								<th class="px-2 py-2 text-right font-normal">Applied</th>
								<th
									v-for="stage in stages"
									:key="stage"
									class="max-w-24 px-2 py-2 text-right font-normal"
								>
									{{ stage }}
								</th>
								<th class="px-2 py-2 text-right font-normal">Hired</th>
								<th class="px-2 py-2 text-right font-normal">
									<span class="inline-flex items-center gap-1"
										>Days open
										<InfoTip
											text="Since the job last opened. Red past the 45-day target."
									/></span>
								</th>
								<th class="px-2 py-2 text-right font-normal">
									<span class="inline-flex items-center gap-1"
										>Overdue
										<InfoTip
											text="Candidates in a stage longer than its time limit."
										/>
									</span>
								</th>
								<th class="ps-2 py-2 text-left font-normal">
									<span class="inline-flex items-center gap-1"
										>Health
										<InfoTip
											text="Stalled: candidates wait and nobody moved stage in 14 days. At risk: someone is overdue, or open over 45 days. On track: neither."
									/></span>
								</th>
							</tr>
						</thead>
						<tbody>
							<tr
								v-for="row in rows"
								:key="row.name"
								class="border-b border-outline-gray-1 hover:bg-surface-gray-1"
							>
								<td class="py-2 pe-3">
									<RouterLink
										:to="jobRoute(row.name)"
										class="flex min-w-0 flex-col hover:underline"
									>
										<span class="truncate font-medium text-ink-gray-9">{{
											row.title
										}}</span>
										<span class="truncate text-xs text-ink-gray-5">{{
											[
												row.department,
												row.hiring_managers.map(personName).join(", "),
											]
												.filter(Boolean)
												.join(" · ") || "—"
										}}</span>
									</RouterLink>
								</td>
								<td :class="NUMBER">{{ row.applied }}</td>
								<td
									v-for="stage in stages"
									:key="stage"
									:class="[NUMBER, stage in row.stages ? '' : 'text-ink-gray-6']"
								>
									{{ stage in row.stages ? row.stages[stage] : "—" }}
								</td>
								<td :class="NUMBER">{{ row.hired }}</td>
								<td
									:class="[
										NUMBER,
										row.days_open > (summary?.days_open_target ?? Infinity)
											? 'text-ink-red-7'
											: '',
									]"
								>
									{{ row.days_open }}d
								</td>
								<td :class="NUMBER">
									<Badge
										v-if="row.overdue"
										theme="red"
										size="sm"
										:label="String(row.overdue)"
									>
										<template #prefix>
											<span class="lucide-clock size-3" aria-hidden="true" />
										</template>
									</Badge>
									<span v-else class="text-ink-gray-6">—</span>
								</td>
								<td class="ps-2 py-2">
									<Badge
										:theme="HEALTH[row.health].theme"
										size="sm"
										:label="HEALTH[row.health].label"
									/>
								</td>
							</tr>
						</tbody>
						<tfoot
							class="sticky bottom-0 z-10 bg-[var(--nh-card-bg,var(--surface-base))] shadow-[inset_0_1px_0_var(--outline-gray-1)]"
						>
							<tr class="font-medium text-ink-gray-9">
								<td class="py-2.5 pe-3">All open jobs</td>
								<td :class="NUMBER">{{ totals.applied }}</td>
								<td v-for="stage in stages" :key="stage" :class="NUMBER">
									{{ totals.stages[stage] }}
								</td>
								<td :class="NUMBER">{{ totals.hired }}</td>
								<td :class="NUMBER">
									{{ totals.daysOpen == null ? "—" : `${totals.daysOpen}d avg` }}
								</td>
								<td :class="[NUMBER, totals.overdue ? 'text-ink-red-7' : '']">
									{{ totals.overdue || "—" }}
								</td>
								<td />
							</tr>
						</tfoot>
					</table>
				</div>
			</DataState>
		</SectionCard>
	</div>
</template>
