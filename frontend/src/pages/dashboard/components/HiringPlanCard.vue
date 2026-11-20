<script setup lang="ts">
import { computed } from "vue";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonBarChart from "../../../components/skeleton/SkeletonBarChart.vue";
import { useDashboardCall, type HiringPlan, type Period } from "../utils/api";
import { niceTicks } from "../../../data/chart";
import { monthLabel, shortMonthLabel } from "../utils/format";

const props = defineProps<{ period: Period }>();

const PLAN_COLOR = "var(--surface-gray-3)";
const ACTUAL_COLOR = "var(--chart-categorical-5)";

const plan = useDashboardCall<HiringPlan>("get_hiring_plan", () => ({ ...props.period }));

// A plan is split over its months, so a period can plan part of a hire. The
// number keeps one decimal (4.5), so it is not rounded up to a hire nobody planned.
const planned = computed(() => plan.data?.planned ?? 0);
const actual = computed(() => plan.data?.actual ?? 0);

const stats = computed(() => [
	{ label: "Planned hires", value: hires(planned.value) },
	{ label: "Actual hires", value: actual.value },
	{ label: "Remaining", value: hires(Math.max(planned.value - actual.value, 0)) },
	{ label: "Overall", value: `${actual.value}/${hires(planned.value)}` },
]);

function hires(value: number): string {
	return value.toLocaleString(undefined, { maximumFractionDigits: 1 });
}

const ticks = computed(() =>
	niceTicks(
		Math.max(0, ...(plan.data?.rows ?? []).flatMap((row) => [row.planned, row.actual])),
		4
	)
);
const top = computed(() => ticks.value[ticks.value.length - 1] || 1);

const months = computed(() =>
	(plan.data?.rows ?? []).map((row) => ({
		key: row.month,
		label: shortMonthLabel(row.month),
		title: `${monthLabel(row.month)}: ${row.actual} hired of ${hires(row.planned)} planned`,
		ratio: `${row.actual}/${hires(row.planned)}`,
		planHeight: `${(row.planned / top.value) * 100}%`,
		actualHeight: `${(row.actual / top.value) * 100}%`,
	}))
);
</script>

<template>
	<SectionCard
		title="Hiring plan vs actual"
		info="Plan: the vacancies of the submitted Staffing Plans, split evenly over each plan's months. Actual: candidates who joined, by their joining date."
	>
		<template #actions>
			<span class="flex gap-3 text-2xs text-ink-gray-6">
				<span class="flex items-center gap-1">
					<span class="h-1 w-3 rounded-full" :style="{ background: PLAN_COLOR }" />Plan
				</span>
				<span class="flex items-center gap-1">
					<span
						class="h-1 w-3 rounded-full"
						:style="{ background: ACTUAL_COLOR }"
					/>Actual
				</span>
			</span>
		</template>
		<DataState
			:loading="plan.pending"
			:refreshing="plan.refreshing"
			:error="plan.error?.message"
			:empty="!planned && !actual"
			title="No hiring plan"
			description="Add a Staffing Plan for this period to compare planned and actual hires per month."
		>
			<template #skeleton><SkeletonBarChart :groups="3" :series="2" /></template>
			<div class="flex flex-col gap-3">
				<div class="grid grid-cols-4 gap-2">
					<span v-for="stat in stats" :key="stat.label" class="flex flex-col gap-1">
						<span class="text-2xs text-ink-gray-5">{{ stat.label }}</span>
						<span class="text-lg font-semibold text-ink-gray-9">{{ stat.value }}</span>
					</span>
				</div>
				<div class="mt-1.5 flex h-48 gap-2">
					<div
						class="flex w-4.5 flex-col justify-between pb-9 text-right text-2xs tabular-nums text-ink-gray-5"
						aria-hidden="true"
					>
						<span v-for="tick in [...ticks].reverse()" :key="tick">{{ tick }}</span>
					</div>
					<div
						class="grid flex-1 gap-2"
						:style="{
							gridTemplateColumns: `repeat(${months.length}, minmax(0, 1fr))`,
						}"
					>
						<div
							v-for="month in months"
							:key="month.key"
							class="flex flex-col items-center"
							:title="month.title"
						>
							<div
								class="flex w-full flex-1 items-end justify-center gap-1 border-b border-outline-gray-2"
							>
								<span
									class="w-3 rounded-t-1"
									:style="{ height: month.planHeight, background: PLAN_COLOR }"
								/>
								<span
									class="w-3 rounded-t-1"
									:style="{
										height: month.actualHeight,
										background: ACTUAL_COLOR,
									}"
								/>
							</div>
							<span class="pt-1.5 text-2xs text-ink-gray-6">{{ month.label }}</span>
							<span class="text-2xs text-ink-gray-5">{{ month.ratio }}</span>
						</div>
					</div>
				</div>
			</div>
		</DataState>
	</SectionCard>
</template>
