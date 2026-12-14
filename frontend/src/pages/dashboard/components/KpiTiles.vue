<script setup lang="ts">
import { computed } from "vue";
import { RouterLink, type RouteLocationRaw } from "vue-router";
import { NumberCard } from "frappe-ui/charts";
import { appliedRoute } from "../../../data/candidates";
import { OPEN_JOBS_ROUTE } from "../../../data/jobs";
import { useDashboardCall, type Metric, type Period, type Summary } from "../utils/api";
import { formatDays, percentChange } from "../utils/format";

const props = defineProps<{
	summary: ReturnType<typeof useDashboardCall<Summary>>;
	compareLabel: string;
	period: Period;
}>();

type Tile = {
	key: keyof Summary;
	label: string;
	format: (value: number) => string;
	negativeIsBetter?: boolean;
	/** The rate already is a percent, so its change is in points, not percent. */
	points?: boolean;
	/** The list behind the number, with its filters. */
	to?: () => RouteLocationRaw;
};

const tiles: Tile[] = [
	{ key: "open_jobs", label: "Open Jobs", format: String, to: () => OPEN_JOBS_ROUTE },
	{ key: "hires", label: "Joined", format: String },
	{
		key: "applications",
		label: "Received Applications",
		format: String,
		to: () => appliedRoute(props.period.from_date, props.period.to_date),
	},
	{
		key: "avg_time_to_hire",
		label: "Avg. Time to Hire",
		format: formatDays,
		negativeIsBetter: true,
	},
	{
		key: "offer_acceptance_rate",
		label: "Job Offer Acceptance Rate",
		format: (value) => `${value}%`,
		points: true,
	},
];

// A tile is null when the user cannot read its doctype, so it is left out. Until
// the first answer comes, every tile shows its loading (or error) state.
const shown = computed(() =>
	props.summary.data
		? tiles
				.map((tile) => ({
					...tile,
					metric: props.summary.data?.[tile.key] as Metric | null,
				}))
				.filter((tile) => tile.metric)
		: tiles.map((tile) => ({ ...tile, metric: null as Metric | null }))
);

function change(tile: Tile, metric: Metric | null): number | null {
	if (!metric) return null;
	if (!tile.points) return percentChange(metric);
	if (metric.value == null || metric.previous == null) return null;
	return Math.round((metric.value - metric.previous) * 10) / 10;
}
</script>

<template>
	<div
		class="grid grid-cols-[repeat(auto-fit,minmax(11rem,1fr))] gap-4 max-sm:grid-cols-2 max-sm:gap-2 max-sm:[&>:last-child:nth-child(odd)]:col-span-2 transition-opacity"
		:class="summary.refreshing ? 'opacity-50' : ''"
		:aria-busy="summary.pending || summary.refreshing"
	>
		<!-- A tile with a list behind it opens that list, filtered. -->
		<component
			:is="tile.to ? RouterLink : 'div'"
			v-for="tile in shown"
			:key="tile.key"
			:to="tile.to?.()"
			class="group rounded-4 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-outline-gray-3"
		>
			<NumberCard
				class="h-full"
				:class="tile.to ? 'transition-colors group-hover:bg-surface-gray-1' : ''"
				:title="tile.label"
				:value="summary.pending ? 0 : tile.metric?.value ?? null"
				:format="tile.format"
				:delta="change(tile, tile.metric)"
				:delta-suffix="tile.points ? ' pts' : '%'"
				:delta-caption="compareLabel"
				:negative-is-better="tile.negativeIsBetter"
				:loading="summary.pending"
				:error="summary.error?.message"
			>
				<template #error="{ error }">
					<div class="text-sm-medium text-ink-red-7">Could not load this number</div>
					<div class="truncate text-p-sm text-ink-gray-5">{{ error }}</div>
				</template>
			</NumberCard>
		</component>
	</div>
</template>
