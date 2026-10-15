<script setup lang="ts">
import { computed } from "vue";
import { NumberCard } from "frappe-ui/charts";
import { useDashboardCall, type Metric, type Period, type Summary } from "../utils/api";
import { formatDays, percentChange } from "../utils/format";

const props = defineProps<{ period: Period; compareLabel: string }>();

const summary = useDashboardCall<Summary>("get_summary", () => ({ ...props.period }));

type Tile = {
	key: keyof Summary;
	label: string;
	format: (value: number) => string;
	negativeIsBetter?: boolean;
	/** The rate already is a percent, so its change is in points, not percent. */
	points?: boolean;
};

const tiles: Tile[] = [
	{ key: "open_jobs", label: "Open Jobs", format: String },
	{ key: "hires", label: "Total Hires", format: String },
	{ key: "applications", label: "Received Applications", format: String },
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
	summary.data
		? tiles
				.map((tile) => ({ ...tile, metric: summary.data?.[tile.key] as Metric | null }))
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
		class="grid grid-cols-[repeat(auto-fit,minmax(12rem,1fr))] gap-4 transition-opacity"
		:class="summary.refreshing ? 'opacity-50' : ''"
		:aria-busy="summary.pending || summary.refreshing"
	>
		<NumberCard
			v-for="tile in shown"
			:key="tile.key"
			:title="tile.label"
			:value="summary.pending ? 0 : tile.metric?.value ?? null"
			:format="tile.format"
			:delta="change(tile, tile.metric)"
			:delta-suffix="tile.points ? ' pts' : '%'"
			:delta-caption="compareLabel"
			:negative-is-better="tile.negativeIsBetter"
			:loading="summary.pending"
			:error="summary.error?.message"
		/>
	</div>
</template>
