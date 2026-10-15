<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Button, Dropdown } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonLineChart from "../../../components/skeleton/SkeletonLineChart.vue";
import TrendChart from "./TrendChart.vue";
import { useDashboardCall, type Period, type TimeToFill } from "../utils/api";
import { useQueryState } from "../../../data/query";

const props = defineProps<{ period: Period; periodLabel: string }>();

const COLORS = [
	"var(--chart-categorical-3)",
	"var(--surface-orange-6)",
	"var(--chart-categorical-1)",
	"var(--chart-categorical-7)",
	"var(--surface-pink-7)",
	"var(--chart-categorical-6)",
];

// Empty: the server picks the department with the most jobs in the period. In the URL.
const department = useQueryState("time_to_fill_department");

const fill = useDashboardCall<TimeToFill>("get_time_to_fill", () => ({
	...props.period,
	department: department.value || undefined,
}));

watch(
	() => fill.data?.department,
	(picked) => {
		if (picked && !department.value) department.value = picked;
	}
);

const departmentOptions = computed(() =>
	(fill.data?.departments ?? []).map((name) => ({
		label: name,
		onClick: () => (department.value = name),
	}))
);

const series = computed(() =>
	(fill.data?.jobs ?? []).map((job, index) => ({
		key: job.name,
		label: job.title,
		color: COLORS[index % COLORS.length],
		values: (fill.data?.rows ?? []).map((row) => (row[job.name] as number | null) ?? null),
	}))
);

const labels = computed(() => (fill.data?.rows ?? []).map((row) => String(row.week)));

const focus = ref<string | null>(null);
</script>

<template>
	<SectionCard
		title="Time to fill by role type"
		:subtitle="`Days each job has been open, week by week, across the ${periodLabel}`"
		info="Days each job has been open at the end of every week. Role type is the job's department."
	>
		<template v-if="departmentOptions.length" #actions>
			<Dropdown :options="departmentOptions" align="end">
				<Button variant="subtle" :label="`Role type: ${fill.data?.department ?? ''}`">
					<template #suffix>
						<span
							class="lucide-chevron-down size-3.5 text-ink-gray-5"
							aria-hidden="true"
						/>
					</template>
				</Button>
			</Dropdown>
		</template>
		<DataState
			:loading="fill.pending"
			:refreshing="fill.refreshing"
			:error="fill.error?.message"
			:empty="!series.length"
			title="No open jobs"
			description="Days open per job, week by week, will show here."
		>
			<template #skeleton><SkeletonLineChart :lines="3" /></template>
			<div class="flex flex-col">
				<div class="mt-4 flex h-65">
					<TrendChart
						:labels="labels"
						:series="series"
						:focus="focus"
						caption="Days each job has been open, at the end of each week"
						unit=" days"
						dots
					/>
				</div>
				<div
					class="mt-3.5 flex flex-wrap justify-center gap-x-5 gap-y-2 text-xs text-ink-gray-7"
				>
					<button
						v-for="s in series"
						:key="s.key"
						type="button"
						class="flex items-center gap-1.5"
						:class="focus && focus !== s.key ? 'opacity-50' : ''"
						@mouseenter="focus = s.key"
						@mouseleave="focus = null"
						@focus="focus = s.key"
						@blur="focus = null"
					>
						<span class="size-2 rounded-full" :style="{ background: s.color }" />{{
							s.label
						}}
					</button>
				</div>
			</div>
		</DataState>
	</SectionCard>
</template>
