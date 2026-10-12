<script setup lang="ts">
import { computed } from "vue";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonBars from "../../../components/skeleton/SkeletonBars.vue";
import ChangeNote from "./ChangeNote.vue";
import { useDashboardCall, type Period, type TimeToHire } from "../utils/api";
import { niceTicks } from "../utils/chart";
import { formatDays, labelOf, percentChange } from "../utils/format";

const props = defineProps<{ period: Period; periodLabel: string; compareLabel: string }>();

const ACTUAL_COLOR = "var(--chart-categorical-5)";

const tth = useDashboardCall<TimeToHire>("get_time_to_hire", () => ({ ...props.period }));

const rows = computed(() => tth.data?.rows ?? []);

const ticks = computed(() =>
	niceTicks(Math.max(0, ...rows.value.map((row) => row.avg_days ?? 0)), 4)
);
const top = computed(() => ticks.value[ticks.value.length - 1] || 1);

// The slowest department is shaded, as the one to look at first.
const slowest = computed(() => {
	const timed = rows.value.filter((row) => row.avg_days != null);
	return timed.length > 1
		? timed.reduce((a, b) => ((b.avg_days ?? 0) > (a.avg_days ?? 0) ? b : a)).department
		: undefined;
});

const openPositions = computed(() => rows.value.reduce((sum, row) => sum + row.open_positions, 0));

const change = computed(() =>
	tth.data
		? percentChange({ value: tth.data.avg_days, previous: tth.data.previous_avg_days })
		: null
);

const number = new Intl.NumberFormat();

function capitalize(text: string): string {
	return text.charAt(0).toUpperCase() + text.slice(1);
}
</script>

<template>
	<SectionCard
		title="Average Time to Hire by Department"
		info="Days from the application to the accepted job offer."
	>
		<template #actions>
			<span class="flex gap-4 text-xs text-ink-gray-7">
				<span class="flex items-center gap-1.5">
					<span class="size-2.5 rounded-1" :style="{ background: ACTUAL_COLOR }" />Actual
				</span>
			</span>
		</template>
		<DataState
			:loading="tth.pending"
			:refreshing="tth.refreshing"
			:error="tth.error?.message"
			:empty="!rows.length"
			title="No hires"
			description="Days from application to accepted offer, per department, will show here."
		>
			<template #skeleton><SkeletonBars :rows="7" /></template>
			<div class="flex flex-col gap-2">
				<span class="text-3xl font-semibold text-ink-gray-9">{{
					formatDays(tth.data?.avg_days)
				}}</span>
				<ChangeNote :change="change" :caption="compareLabel" negative-is-better />
				<div class="mt-2 overflow-x-auto">
					<div class="tth-table">
						<div class="tth-grid h-8 items-center px-2 text-xs text-ink-gray-5">
							<span>Department</span>
							<span />
							<span class="text-right">Hires</span>
							<span class="text-right">No. of openings</span>
							<span class="text-right">Avg. TTH</span>
						</div>
						<div
							v-for="row in rows"
							:key="row.department ?? ''"
							class="tth-grid h-13.5 items-center rounded-4 px-2 text-xs tabular-nums"
							:class="row.department === slowest ? 'bg-surface-gray-1' : ''"
						>
							<span class="truncate text-right text-ink-gray-7">{{
								labelOf(row.department)
							}}</span>
							<span class="flex flex-col gap-1">
								<span
									v-if="row.avg_days != null"
									class="h-2 rounded-r-1"
									:style="{
										width: `${(row.avg_days / top) * 100}%`,
										background: ACTUAL_COLOR,
									}"
								/>
							</span>
							<span class="text-right text-ink-gray-8">{{ row.hires }}</span>
							<span class="text-right text-ink-gray-8">{{
								row.open_positions
							}}</span>
							<span class="text-right text-ink-gray-9">{{
								formatDays(row.avg_days)
							}}</span>
						</div>
						<div class="tth-grid items-center px-2">
							<span />
							<span class="flex justify-between pt-1.5 text-2xs text-ink-gray-5">
								<span v-for="tick in ticks" :key="tick">{{ tick }} days</span>
							</span>
							<span /><span /><span />
						</div>
						<div
							class="tth-grid mt-3 h-8.5 items-center rounded-4 bg-surface-gray-1 px-2 text-xs tabular-nums"
						>
							<span class="text-ink-gray-6">All department</span>
							<span class="truncate text-ink-gray-5">
								{{ capitalize(periodLabel) }} · weighted by hires ({{
									number.format(tth.data?.total_days ?? 0)
								}}
								days ÷ {{ tth.data?.hires }} hires)
							</span>
							<span class="text-right font-medium text-ink-gray-9">{{
								tth.data?.hires
							}}</span>
							<span class="text-right font-medium text-ink-gray-9">{{
								openPositions
							}}</span>
							<span class="text-right font-medium text-ink-gray-9">
								{{ formatDays(tth.data?.avg_days) }}
							</span>
						</div>
					</div>
				</div>
			</div>
		</DataState>
	</SectionCard>
</template>

<style scoped>
.tth-table {
	min-width: 51.25rem;
}

.tth-grid {
	display: grid;
	grid-template-columns:
		theme("spacing.30") minmax(0, 1fr) theme("spacing.22") theme("spacing.30")
		theme("spacing.32");
	gap: theme("spacing.3");
}
</style>
