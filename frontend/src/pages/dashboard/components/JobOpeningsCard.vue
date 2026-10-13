<script setup lang="ts">
import { computed, ref } from "vue";
import { Button, Dropdown } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import DataTable, { type DataTableColumn } from "../../../components/DataTable.vue";
import JobTableToolbar from "./JobTableToolbar.vue";
import { useDashboardCall, type JobOpenings } from "../utils/api";
import { useQueryState } from "../../../data/query";
import { labelOf } from "../utils/format";

const ROWS = 5;
// A job open longer than this shows its days in red.
const DAYS_OPEN_WARNING = 30;

const search = useQueryState("openings_q");
const department = useQueryState("openings_department");

const openings = useDashboardCall<JobOpenings>("get_job_openings", () => ({
	search: search.value || undefined,
	department: department.value || undefined,
	limit: ROWS,
}));

type Row = JobOpenings["rows"][number];
type ColumnKey = "department" | "filled" | "days_open";

// Note: Name is always shown. The rest can be hidden from the Columns menu.
const COLUMNS: (DataTableColumn & { key: ColumnKey })[] = [
	{ key: "department", label: "Department", width: "minmax(0,1.4fr)" },
	{ key: "filled", label: "Filled", width: "minmax(0,0.8fr)" },
	{ key: "days_open", label: "Days open", width: "minmax(0,0.8fr)" },
	// TODO: add Priority (a pill: High red, Medium amber, Low gray), Recruiter and
	// Hiring manager once Job Opening has those fields. The design shows all three.
];

const hidden = ref<ColumnKey[]>([]);
const visible = computed<DataTableColumn[]>(() => [
	{ key: "title", label: "Name", width: "minmax(12.5rem,2.2fr)" },
	...COLUMNS.filter((column) => !hidden.value.includes(column.key)),
]);

const columnOptions = computed(() =>
	COLUMNS.map((column) => ({
		label: column.label,
		switch: true as const,
		switchValue: !hidden.value.includes(column.key),
		onClick: (shown: boolean) => {
			hidden.value = shown
				? hidden.value.filter((key) => key !== column.key)
				: [...hidden.value, column.key];
		},
	}))
);

function text(row: Row, key: string): string {
	switch (key) {
		case "department":
			return labelOf(row.department);
		case "filled":
			return row.vacancies ? `${row.filled}/${row.vacancies}` : String(row.filled);
		case "days_open":
			return `${row.days_open}d`;
		default:
			return row.title;
	}
}

function candidatesRoute(row: Row) {
	return { name: "Candidates", query: { job: row.name } };
}
</script>

<template>
	<SectionCard title="Job Opening" info="Open jobs, oldest first.">
		<template #actions>
			<JobTableToolbar
				v-model:search="search"
				v-model:department="department"
				:departments="openings.data?.departments ?? []"
				desk-list="job-opening"
			>
				<Dropdown :options="columnOptions" align="end">
					<Button variant="subtle" label="Columns" />
				</Dropdown>
			</JobTableToolbar>
		</template>
		<DataTable
			:columns="visible"
			:rows="openings.data?.rows ?? []"
			:row-route="candidatesRoute"
			storage-key="dashboard-job-openings"
			min-table-width="56.25rem"
			:skeleton-rows="ROWS"
			:loading="openings.pending"
			:refreshing="openings.refreshing"
			:error="openings.error?.message"
			empty-title="No open jobs"
			:empty-description="
				search || department
					? 'No open job matches these filters.'
					: 'Open jobs, filled positions and days open will show here.'
			"
		>
			<template #cell="{ column, row }">
				<span
					class="truncate tabular-nums"
					:class="[
						column.key === 'title' ? 'font-medium text-ink-gray-9' : '',
						column.key === 'days_open' && row.days_open > DAYS_OPEN_WARNING
							? 'text-ink-red-7'
							: '',
					]"
				>
					{{ text(row, column.key) }}
				</span>
			</template>
		</DataTable>
		<Button
			class="mt-2.5 self-start"
			variant="subtle"
			:route="{ name: 'Jobs' }"
			label="See all job opening →"
		/>
	</SectionCard>
</template>
