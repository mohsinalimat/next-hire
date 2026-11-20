<script setup lang="ts">
import { computed } from "vue";
import { Badge } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonBars from "../../../components/skeleton/SkeletonBars.vue";
import { useDashboardCall, type ApplicantSources, type Period } from "../utils/api";
import { seriesColor } from "../../../data/chart";
import { labelOf, share } from "../utils/format";

const props = defineProps<{ period: Period; periodLabel: string }>();

const sources = useDashboardCall<ApplicantSources>("get_applicant_sources", () => ({
	...props.period,
}));

const rows = computed(() => {
	const total = sources.data?.total ?? 0;
	return (sources.data?.rows ?? []).map((row, index) => ({
		key: `${row.kind ?? "source"}:${row.source ?? ""}`,
		label: labelOf(row.source),
		campaign: row.kind === "campaign",
		count: row.count,
		pct: share(row.count, total),
		color: seriesColor(index, row.source),
	}));
});
</script>

<template>
	<SectionCard title="Applicants by source">
		<DataState
			:loading="sources.pending"
			:refreshing="sources.refreshing"
			:error="sources.error?.message"
			:empty="!sources.data?.total"
			title="No applicants"
			description="Where applicants come from will show here."
		>
			<template #skeleton><SkeletonBars :rows="6" /></template>
			<div class="flex flex-1 flex-col gap-3.5">
				<div class="flex flex-col gap-4">
					<div v-for="row in rows" :key="row.key" class="flex flex-col gap-1.5">
						<span class="flex justify-between text-xs">
							<span class="flex items-center gap-1.5 text-ink-gray-7">
								{{ row.label }}
								<Badge v-if="row.campaign" size="sm" label="campaign" />
							</span>
							<span class="tabular-nums text-ink-gray-6">
								<span class="text-ink-gray-9">{{ row.count }}</span> ·
								{{ row.pct }}
							</span>
						</span>
						<span class="block h-1.5 rounded-full bg-surface-gray-2">
							<span
								class="block h-full rounded-full"
								:style="{ width: row.pct, background: row.color }"
							/>
						</span>
					</div>
				</div>
				<span
					class="mt-auto border-t border-outline-gray-1 pt-2.5 text-xs text-ink-gray-6"
				>
					{{ sources.data?.total }} applicants in the {{ periodLabel }}
				</span>
			</div>
		</DataState>
	</SectionCard>
</template>
