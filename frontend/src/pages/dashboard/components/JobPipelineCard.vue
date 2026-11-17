<script setup lang="ts">
import { computed } from "vue";
import { Button, MultiSelect } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import DataTable, { type DataTableColumn } from "../../../components/DataTable.vue";
import JobTableToolbar from "./JobTableToolbar.vue";
import { useDashboardCall, type JobPipeline } from "../utils/api";
import { useQueryJson, useQueryState } from "../../../data/query";
import { labelOf } from "../utils/format";
import { jobRoute, placeLabel } from "../../../data/jobs";

const ROWS = 5;
// Without a choice in the URL, the first this many stages show as columns.
const DEFAULT_STAGES = 5;

const search = useQueryState("pipeline_q");
const department = useQueryState("pipeline_department");
// The stage columns picked in the Columns menu. null (not in the URL) means the first
// DEFAULT_STAGES; an empty list means the user cleared every stage column.
const picked = useQueryJson<string[] | null>(
	"pipeline_stages",
	null,
	(value): value is string[] | null =>
		value === null || (Array.isArray(value) && value.every((item) => typeof item === "string"))
);

const pipeline = useDashboardCall<JobPipeline>("get_job_pipeline", () => ({
	search: search.value || undefined,
	department: department.value || undefined,
	limit: ROWS,
}));

type Row = JobPipeline["rows"][number];

const allStages = computed(() => pipeline.data?.stages ?? []);
const shownStages = computed({
	get: () =>
		picked.value === null
			? allStages.value.slice(0, DEFAULT_STAGES)
			: allStages.value.filter((stage) => picked.value!.includes(stage)),
	set: (stages: string[]) => {
		// Keep the stage order. Picking exactly the default columns leaves the URL plain.
		const ordered = allStages.value.filter((stage) => stages.includes(stage));
		const isDefault =
			ordered.join("\n") === allStages.value.slice(0, DEFAULT_STAGES).join("\n");
		picked.value = isDefault ? null : ordered;
	},
});
const stageOptions = computed(() =>
	allStages.value.map((stage) => ({ label: stage, value: stage }))
);

const columns = computed<DataTableColumn[]>(() => [
	{ key: "title", label: "Job Title", width: "minmax(14rem,2fr)" },
	{ key: "applied", label: "Applied", width: "5rem", align: "right" },
	{ key: "active", label: "Active", width: "5rem", align: "right" },
	...shownStages.value.map((stage) => ({
		key: `stage:${stage}`,
		label: stage,
		width: "6rem",
		align: "right" as const,
	})),
	{ key: "hired", label: "Hired", width: "5rem", align: "right" },
]);

function value(row: Row, key: string): string | number {
	if (key.startsWith("stage:")) return row.stages[key.slice("stage:".length)] ?? "-";
	return row[key as "applied" | "active" | "hired"];
}

function rowRoute(row: Row) {
	return jobRoute(row.name);
}

function meta(row: Row): string {
	const openings = `${row.vacancies} ${row.vacancies === 1 ? "opening" : "openings"}`;
	return [
		labelOf(row.department),
		placeLabel(row.location, row.work_mode),
		row.vacancies ? openings : null,
	]
		.filter(Boolean)
		.join(" · ");
}
</script>

<template>
	<SectionCard
		title="Job Pipeline"
		info="Open jobs. A stage column counts the active candidates in that stage now. Pick the stages in Columns."
	>
		<template #actions>
			<JobTableToolbar
				v-model:search="search"
				v-model:department="department"
				desk-list="job-opening"
			>
				<MultiSelect
					v-if="allStages.length"
					v-model="shownStages"
					:options="stageOptions"
					placeholder="Search stages"
					align="end"
				>
					<template #trigger>
						<Button variant="ghost" label="Columns" />
					</template>
				</MultiSelect>
			</JobTableToolbar>
		</template>
		<DataTable
			:columns="columns"
			:rows="pipeline.data?.rows ?? []"
			:row-route="rowRoute"
			row-class="min-h-14"
			:skeleton-row-height="56"
			storage-key="dashboard-job-pipeline"
			min-table-width="67.5rem"
			:skeleton-rows="ROWS"
			:loading="pipeline.pending"
			:refreshing="pipeline.refreshing"
			:error="pipeline.error?.message"
			empty-title="No open jobs"
			:empty-description="
				search || department
					? 'No open job matches these filters.'
					: 'Candidates in each stage, per job, will show here.'
			"
		>
			<template #cell="{ column, row }">
				<span v-if="column.key === 'title'" class="flex min-w-0 flex-col gap-1">
					<span class="truncate font-medium text-ink-gray-9">{{ row.title }}</span>
					<span class="truncate text-xs text-ink-gray-5">{{ meta(row) }}</span>
				</span>
				<span
					v-else
					class="tabular-nums"
					:class="column.key === 'active' ? 'font-semibold text-ink-gray-9' : ''"
				>
					{{ value(row, column.key) }}
				</span>
			</template>
		</DataTable>
		<Button
			class="mt-2.5 self-start"
			variant="subtle"
			:route="{ name: 'JobPipeline' }"
			label="See all pipeline →"
		/>
	</SectionCard>
</template>
