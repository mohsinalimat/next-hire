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
					<table class="tth-table w-full text-xs tabular-nums">
						<caption class="sr-only">
							Average time to hire by department
						</caption>
						<colgroup>
							<col class="w-34" />
							<col />
							<col class="w-22" />
							<col class="w-30" />
							<col class="w-32" />
						</colgroup>
						<thead>
							<tr class="h-8 text-ink-gray-5">
								<th scope="col" class="text-left font-normal">Department</th>
								<th scope="col" class="font-normal">
									<span class="sr-only">Bar</span>
								</th>
								<th scope="col" class="text-right font-normal">Hires</th>
								<th scope="col" class="text-right font-normal">No. of openings</th>
								<th scope="col" class="text-right font-normal">Avg. TTH</th>
							</tr>
						</thead>
						<tbody>
							<tr
								v-for="row in rows"
								:key="row.department ?? ''"
								class="h-13.5"
								:class="row.department === slowest ? 'shaded' : ''"
							>
								<th
									scope="row"
									class="truncate text-right font-normal text-ink-gray-7"
								>
									{{ labelOf(row.department) }}
								</th>
								<td aria-hidden="true">
									<span
										v-if="row.avg_days != null"
										class="block h-2 rounded-r-1"
										:style="{
											width: `${(row.avg_days / top) * 100}%`,
											background: ACTUAL_COLOR,
										}"
									/>
								</td>
								<td class="text-right text-ink-gray-8">{{ row.hires }}</td>
								<td class="text-right text-ink-gray-8">
									{{ row.open_positions }}
								</td>
								<td class="text-right text-ink-gray-9">
									{{ formatDays(row.avg_days) }}
								</td>
							</tr>
						</tbody>
						<tfoot>
							<!-- The scale under the bars. Screen readers get the days in the Avg. TTH column. -->
							<tr aria-hidden="true">
								<td />
								<td>
									<span
										class="flex justify-between pt-1.5 text-2xs text-ink-gray-5"
									>
										<span v-for="tick in ticks" :key="tick"
											>{{ tick }} days</span
										>
									</span>
								</td>
								<td />
								<td />
								<td />
							</tr>
							<tr aria-hidden="true" class="h-3">
								<td colspan="5" />
							</tr>
							<tr class="shaded h-8.5">
								<th scope="row" class="text-left font-normal text-ink-gray-6">
									All department
								</th>
								<td class="truncate text-ink-gray-5">
									{{ capitalize(periodLabel) }} · weighted by hires ({{
										number.format(tth.data?.total_days ?? 0)
									}}
									days ÷ {{ tth.data?.hires }} hires)
								</td>
								<td class="text-right font-medium text-ink-gray-9">
									{{ tth.data?.hires }}
								</td>
								<td class="text-right font-medium text-ink-gray-9">
									{{ openPositions }}
								</td>
								<td class="text-right font-medium text-ink-gray-9">
									{{ formatDays(tth.data?.avg_days) }}
								</td>
							</tr>
						</tfoot>
					</table>
				</div>
			</div>
		</DataState>
	</SectionCard>
</template>

<style scoped>
.tth-table {
	min-width: 51.25rem;
	table-layout: fixed;
	border-collapse: separate;
	border-spacing: 0;
}

.tth-table th,
.tth-table td {
	padding: 0 theme("spacing[1.5]");
	vertical-align: middle;
}

.tth-table tr > :first-child {
	padding-left: theme("spacing.2");
}

.tth-table tr > :last-child {
	padding-right: theme("spacing.2");
}

.tth-table tr.shaded > * {
	background: var(--surface-gray-1);
}

.tth-table tr.shaded > :first-child {
	border-radius: theme("borderRadius.4") 0 0 theme("borderRadius.4");
}

.tth-table tr.shaded > :last-child {
	border-radius: 0 theme("borderRadius.4") theme("borderRadius.4") 0;
}
</style>
