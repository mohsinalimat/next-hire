<script setup lang="ts">
import { computed } from "vue";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonBarChart from "../../../components/skeleton/SkeletonBarChart.vue";
import ChangeNote from "./ChangeNote.vue";
import TrendChart from "../../../components/charts/TrendChart.vue";
import { useDashboardCall, type Applications, type Period } from "../utils/api";
import { dayLabel, monthLabel, percentChange, shortMonthLabel } from "../utils/format";

const props = defineProps<{ period: Period; compareLabel: string }>();

const applications = useDashboardCall<Applications>("get_applications", () => ({
	...props.period,
}));

const rows = computed(() => applications.data?.rows ?? []);
const weekly = computed(() => applications.data?.grain === "week");

const labels = computed(() =>
	rows.value.map((row) => (weekly.value ? dayLabel(row.period) : shortMonthLabel(row.period)))
);

const series = computed(() => [
	{
		key: "applications",
		label: "Application",
		color: "var(--surface-orange-6)",
		values: rows.value.map((row) => row.count),
	},
]);

function tooltipTitle(index: number): string {
	const row = rows.value[index];
	return weekly.value ? `Week of ${dayLabel(row.period)}` : monthLabel(row.period);
}

const change = computed(() =>
	applications.data
		? percentChange({ value: applications.data.total, previous: applications.data.previous })
		: null
);
</script>

<template>
	<SectionCard title="Total applications">
		<DataState
			:loading="applications.pending"
			:refreshing="applications.refreshing"
			:error="applications.error?.message"
			:empty="!applications.data?.total"
			title="No applications"
			description="Applications per month will show here."
		>
			<template #skeleton><SkeletonBarChart :groups="3" /></template>
			<div class="flex flex-col gap-1.5">
				<span class="text-3xl font-semibold text-ink-gray-9">{{
					applications.data?.total
				}}</span>
				<ChangeNote :change="change" :caption="compareLabel" />
				<div class="mt-3 flex h-57">
					<TrendChart
						:labels="labels"
						:series="series"
						:caption="weekly ? 'Applications per week' : 'Applications per month'"
						:tooltip-title="tooltipTitle"
						area
					/>
				</div>
			</div>
		</DataState>
	</SectionCard>
</template>
