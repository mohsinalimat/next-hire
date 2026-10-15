<script setup lang="ts">
import { computed } from "vue";
import { Button } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import DataTable, { type DataTableColumn } from "../../../components/DataTable.vue";
import JobTableToolbar from "./JobTableToolbar.vue";
import { useDashboardCall, type JobPipeline } from "../utils/api";
import { useQueryState } from "../../../data/query";
import { labelOf } from "../utils/format";

const ROWS = 5;

const search = useQueryState("pipeline_q");
const department = useQueryState("pipeline_department");

const pipeline = useDashboardCall<JobPipeline>("get_job_pipeline", () => ({
	search: search.value || undefined,
	department: department.value || undefined,
	limit: ROWS,
}));

type Row = JobPipeline["rows"][number];

const columns = computed<DataTableColumn[]>(() => [
	{ key: "title", label: "Role", width: "minmax(15rem,2fr)" },
	{ key: "applied", label: "Applied/Open", width: "7rem", align: "right" },
	{ key: "active", label: "Active", width: "6rem", align: "right" },
	...(pipeline.data?.stages ?? []).map((stage) => ({
		key: `stage:${stage}`,
		label: stage,
		width: "10rem",
		align: "right" as const,
	})),
	{ key: "hired", label: "Hired", width: "6rem", align: "right" },
]);

function value(row: Row, key: string): string | number {
	if (key.startsWith("stage:")) return row.stages[key.slice("stage:".length)] ?? "-";
	return row[key as "applied" | "active" | "hired"];
}

function candidatesRoute(row: Row) {
	return { name: "Candidates", query: { job: row.name } };
}

function meta(row: Row): string {
	const openings = `${row.vacancies} ${row.vacancies === 1 ? "opening" : "openings"}`;
	return [labelOf(row.department), row.location, row.vacancies ? openings : null]
		.filter(Boolean)
		.join(" · ");
}
</script>

<template>
	<SectionCard
		title="Job Pipeline"
		info="Open jobs. The stage columns are the interview types used on these jobs."
	>
		<template #actions>
			<JobTableToolbar
				v-model:search="search"
				v-model:department="department"
				:departments="pipeline.data?.departments ?? []"
				desk-list="job-opening"
			/>
		</template>
		<DataTable
			:columns="columns"
			:rows="pipeline.data?.rows ?? []"
			:row-route="candidatesRoute"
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
