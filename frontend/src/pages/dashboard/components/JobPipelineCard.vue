<script setup lang="ts">
import { computed, ref } from "vue";
import { Button } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonTable from "../../../components/skeleton/SkeletonTable.vue";
import JobTableToolbar from "./JobTableToolbar.vue";
import { useDashboardCall, type JobPipeline } from "../utils/api";
import { labelOf } from "../utils/format";

const ROWS = 5;

const search = ref("");
const department = ref("");

const pipeline = useDashboardCall<JobPipeline>("get_job_pipeline", () => ({
	search: search.value || undefined,
	department: department.value || undefined,
	limit: ROWS,
}));

type Row = JobPipeline["rows"][number];

// Applied and Active come first, then the interview stages, then Hired.
const columns = computed(() => [
	{ key: "applied", label: "Applied/Open", value: (row: Row) => row.applied, strong: false },
	{ key: "active", label: "Active", value: (row: Row) => row.active, strong: true },
	...(pipeline.data?.stages ?? []).map((stage) => ({
		key: stage,
		label: stage,
		value: (row: Row) => row.stages[stage] ?? "-",
		strong: false,
	})),
	{ key: "hired", label: "Hired", value: (row: Row) => row.hired, strong: false },
]);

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
		<DataState
			:loading="pipeline.pending"
			:refreshing="pipeline.refreshing"
			:error="pipeline.error?.message"
			:empty="!pipeline.data?.rows.length"
			title="No open jobs"
			:description="
				search || department
					? 'No open job matches these filters.'
					: 'Candidates in each stage, per job, will show here.'
			"
		>
			<template #skeleton>
				<SkeletonTable :columns="[2.2, 1, 1, 1, 1, 1, 1, 1, 1]" :rows="5" />
			</template>
			<div class="flex flex-col">
				<div class="-mx-3.5 overflow-x-auto">
					<table
						class="pipeline-table w-full border-collapse text-sm tabular-nums text-ink-gray-7"
					>
						<thead>
							<tr>
								<th scope="col" class="w-70 text-left">Role</th>
								<th
									v-for="column in columns"
									:key="column.key"
									scope="col"
									class="max-w-40 truncate text-left"
									:title="column.label"
								>
									{{ column.label }}
								</th>
							</tr>
						</thead>
						<tbody>
							<tr v-for="row in pipeline.data?.rows" :key="row.name">
								<th scope="row" class="text-left font-normal">
									<span class="flex flex-col gap-1">
										<span class="font-medium text-ink-gray-9">{{
											row.title
										}}</span>
										<span class="text-ink-gray-5">{{ meta(row) }}</span>
									</span>
								</th>
								<td
									v-for="column in columns"
									:key="column.key"
									:class="column.strong ? 'font-semibold text-ink-gray-9' : ''"
								>
									{{ column.value(row) }}
								</td>
							</tr>
						</tbody>
					</table>
				</div>
				<Button
					class="mt-2.5 self-start"
					variant="subtle"
					:route="{ name: 'JobPipeline' }"
					label="See all pipeline →"
				/>
			</div>
		</DataState>
	</SectionCard>
</template>

<style scoped>
.pipeline-table {
	min-width: 67.5rem;
}

.pipeline-table thead th {
	height: theme("spacing.11");
	padding: 0 theme("spacing[3.5]");
	font-weight: inherit;
	white-space: nowrap;
	color: var(--ink-gray-5);
	border-bottom: 1px solid var(--outline-gray-1);
}

.pipeline-table tbody th,
.pipeline-table tbody td {
	border-bottom: 1px solid var(--outline-gray-1);
	border-right: 1px solid var(--outline-gray-1);
}

.pipeline-table tbody th {
	padding: theme("spacing.3") theme("spacing[3.5]");
}

.pipeline-table tbody td {
	padding: 0 theme("spacing[3.5]");
}

.pipeline-table tbody td:last-child {
	border-right: 0;
}
</style>
