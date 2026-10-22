<script setup lang="ts">
import { computed } from "vue";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonDonut from "../../../components/skeleton/SkeletonDonut.vue";
import { useDashboardCall, type HiresByDepartment, type Period } from "../utils/api";
import { labelOf, share } from "../utils/format";

const props = defineProps<{ period: Period }>();

const hires = useDashboardCall<HiresByDepartment>("get_hires_by_department", () => ({
	...props.period,
}));

const COLORS = [
	"var(--surface-orange-6)",
	"var(--chart-categorical-2)",
	"var(--chart-categorical-5)",
	"var(--chart-categorical-1)",
	"var(--chart-categorical-3)",
	"var(--surface-pink-7)",
	"var(--chart-categorical-7)",
];
const OTHERS_COLOR = "var(--surface-gray-3)";

const total = computed(() => hires.data?.total ?? 0);

const slices = computed(() =>
	(hires.data?.rows ?? []).map((row, index) => ({
		label: row.others ? "Others" : labelOf(row.department),
		hires: row.hires,
		color: row.others ? OTHERS_COLOR : COLORS[index % COLORS.length],
		pct: share(row.hires, total.value),
	}))
);

const ring = computed(() => {
	let start = 0;
	const stops = slices.value.map((slice) => {
		const end = start + (slice.hires / (total.value || 1)) * 100;
		const stop = `${slice.color} ${start.toFixed(2)}% ${end.toFixed(2)}%`;
		start = end;
		return stop;
	});
	return `conic-gradient(${stops.join(", ")})`;
});
</script>

<template>
	<SectionCard title="Hires by department" info="Candidates who joined in this period.">
		<DataState
			:loading="hires.pending"
			:refreshing="hires.refreshing"
			:error="hires.error?.message"
			:empty="!total"
			title="No hires"
			description="Hires per department will show here."
		>
			<template #skeleton><SkeletonDonut /></template>
			<div class="flex flex-wrap items-start gap-6 py-3">
				<div
					role="img"
					:aria-label="`Hires by department, ${total} total hires`"
					class="flex size-35 shrink-0 items-center justify-center rounded-full"
					:style="{ background: ring }"
				>
					<div
						class="flex size-24 flex-col items-center justify-center gap-0.5 rounded-full bg-[var(--nh-card-bg,var(--surface-base))]"
					>
						<span class="text-lg font-semibold text-ink-gray-9">{{ total }}</span>
						<span class="text-2xs text-ink-gray-6">Total Hires</span>
					</div>
				</div>
				<div class="flex grow basis-35 flex-col gap-2.5">
					<span
						v-for="slice in slices"
						:key="slice.label"
						class="flex items-center gap-2 text-xs"
					>
						<span
							class="size-2 shrink-0 rounded-full"
							:style="{ background: slice.color }"
						/>
						<span
							class="min-w-0 flex-1 truncate text-ink-gray-7"
							:title="slice.label"
							>{{ slice.label }}</span
						>
						<span class="tabular-nums text-ink-gray-6"
							>{{ slice.hires }} ({{ slice.pct }})</span
						>
					</span>
				</div>
			</div>
		</DataState>
	</SectionCard>
</template>
