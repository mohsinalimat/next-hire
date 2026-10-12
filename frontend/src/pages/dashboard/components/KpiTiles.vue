<script setup lang="ts">
import { computed } from "vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonStats from "../../../components/skeleton/SkeletonStats.vue";
import ChangeNote from "./ChangeNote.vue";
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

// A tile is null when the user cannot read its doctype, so it is left out.
const shown = computed(() =>
	tiles
		.map((tile) => ({ ...tile, metric: summary.data?.[tile.key] as Metric | null }))
		.filter((tile) => tile.metric)
);

function change(tile: Tile, metric: Metric): number | null {
	if (!tile.points) return percentChange(metric);
	if (metric.value == null || metric.previous == null) return null;
	return Math.round((metric.value - metric.previous) * 10) / 10;
}
</script>

<template>
	<DataState
		:loading="summary.pending"
		:refreshing="summary.refreshing"
		:error="summary.error?.message"
		:empty="false"
		title="No hiring numbers for this period"
	>
		<template #skeleton><SkeletonStats :count="5" tiles /></template>
		<div class="grid grid-cols-[repeat(auto-fit,minmax(12rem,1fr))] gap-4">
			<div
				v-for="tile in shown"
				:key="tile.key"
				class="flex flex-col rounded-6 border border-outline-gray-1 px-4 py-3.5"
			>
				<span class="truncate text-sm leading-tight text-ink-gray-6">{{
					tile.label
				}}</span>
				<span
					class="mt-3 text-4xl font-semibold leading-none tabular-nums text-ink-gray-9"
				>
					{{ tile.metric!.value == null ? "—" : tile.format(tile.metric!.value) }}
				</span>
				<ChangeNote
					class="mt-2"
					:change="change(tile, tile.metric!)"
					:caption="compareLabel"
					:negative-is-better="tile.negativeIsBetter"
					:unit="tile.points ? ' pts' : '%'"
				/>
			</div>
		</div>
	</DataState>
</template>
