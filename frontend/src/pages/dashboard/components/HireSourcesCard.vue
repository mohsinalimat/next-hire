<script setup lang="ts">
import { computed } from "vue";
import { Badge } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonTable from "../../../components/skeleton/SkeletonTable.vue";
import { useDashboardCall, type HireSources, type Period } from "../utils/api";
import { seriesColor } from "../../../data/chart";
import { labelOf, share } from "../utils/format";

const props = defineProps<{ period: Period }>();

// A hire rate at or above this reads as a strong source.
const STRONG_RATE = 15;

const sources = useDashboardCall<HireSources>("get_hire_sources", () => ({ ...props.period }));

const total = computed(() => sources.data?.total ?? 0);

const all = computed(() =>
	(sources.data?.rows ?? []).map((row, index) => ({
		key: `${row.kind ?? "source"}:${row.source ?? ""}`,
		label: labelOf(row.source),
		campaign: row.kind === "campaign",
		hires: row.hires,
		applicants: row.applicants,
		share: share(row.hires, total.value),
		applicantShare: share(row.applicants, sources.data?.applicants ?? 0),
		// Of the applicants from this source in the period, the share who joined.
		rate: row.applicants ? Math.round((row.hired_applicants / row.applicants) * 100) : null,
		color: seriesColor(index, row.source),
	}))
);

// The table lists sources that led to a hire. The rest only feed the insight.
const rows = computed(() => all.value.filter((row) => row.hires));

// The source with the best hire rate, against the source most applicants come from.
const insight = computed(() => {
	const best = [...rows.value]
		.filter((row) => row.rate != null)
		.sort((a, b) => (b.rate ?? 0) - (a.rate ?? 0))[0];
	if (!best) return null;
	const biggest = [...all.value].sort((a, b) => b.applicants - a.applicants)[0];
	const comparison =
		biggest && biggest.label !== best.label
			? { label: biggest.label, rate: biggest.rate ?? 0 }
			: null;
	return { best, comparison };
});
</script>

<template>
	<SectionCard title="Sources of hire">
		<DataState
			:loading="sources.pending"
			:refreshing="sources.refreshing"
			:error="sources.error?.message"
			:empty="!total"
			title="No hires"
			description="Which sources lead to hires will show here."
		>
			<template #skeleton><SkeletonTable :columns="[2, 1, 1, 1]" :rows="5" /></template>
			<div class="flex flex-1 flex-col gap-3">
				<div class="flex h-2.5 gap-0.5 overflow-hidden rounded-1" aria-hidden="true">
					<span
						v-for="row in rows"
						:key="row.key"
						:style="{ flexGrow: row.hires, background: row.color }"
					/>
				</div>
				<div class="sources-grid mt-0.5 text-2xs text-ink-gray-5">
					<span />
					<span>Source</span>
					<span class="text-right">Hires</span>
					<span class="text-right">Share</span>
					<span class="text-right">Hire rate</span>
				</div>
				<div class="-mt-1 flex flex-col gap-2.5">
					<span
						v-for="row in rows"
						:key="row.key"
						class="sources-grid items-center text-xs tabular-nums"
					>
						<span class="size-2.5 rounded-1" :style="{ background: row.color }" />
						<span class="flex min-w-0 items-center gap-1.5 text-ink-gray-7">
							<span class="truncate">{{ row.label }}</span>
							<Badge v-if="row.campaign" size="sm" label="campaign" />
						</span>
						<span class="text-right text-ink-gray-9">{{ row.hires }}</span>
						<span class="text-right text-ink-gray-5">{{ row.share }}</span>
						<span
							class="text-right"
							:class="
								(row.rate ?? 0) >= STRONG_RATE
									? 'font-medium text-ink-green-7'
									: 'text-ink-gray-7'
							"
						>
							{{ row.rate == null ? "—" : `${row.rate}%` }}
						</span>
					</span>
				</div>
				<span
					v-if="insight"
					class="mt-auto flex items-start gap-1.5 border-t border-outline-gray-1 pt-2.5 text-xs text-ink-gray-6"
				>
					<span class="lucide-info mt-px size-3.5 shrink-0" aria-hidden="true" />
					<span>
						<span class="text-ink-gray-9">{{ insight.best.label }}</span>
						is {{ insight.best.applicantShare }} of applicants
						{{ insight.comparison ? "but" : "and" }} {{ insight.best.share }} of hires,
						a {{ insight.best.rate }}% hire rate<template v-if="insight.comparison">
							against {{ insight.comparison.rate }}% from
							{{ insight.comparison.label }}</template
						>.
					</span>
				</span>
			</div>
		</DataState>
	</SectionCard>
</template>

<style scoped>
.sources-grid {
	display: grid;
	grid-template-columns:
		theme("spacing[2.5]") minmax(0, 1fr) theme("spacing.10") theme("spacing.10")
		theme("spacing.16");
	gap: theme("spacing.2");
}
</style>
