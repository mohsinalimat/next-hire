<script setup lang="ts">
import { computed, ref } from "vue";
import { Button, Dropdown } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonTable from "../../../components/skeleton/SkeletonTable.vue";
import JobTableToolbar from "./JobTableToolbar.vue";
import { useDashboardCall, type JobOpenings } from "../utils/api";
import { labelOf } from "../utils/format";

const ROWS = 5;
// A job open longer than this shows its days in red.
const DAYS_OPEN_WARNING = 30;

const search = ref("");
const department = ref("");

const openings = useDashboardCall<JobOpenings>("get_job_openings", () => ({
	search: search.value || undefined,
	department: department.value || undefined,
	limit: ROWS,
}));

type Row = JobOpenings["rows"][number];
type ColumnKey = "department" | "filled" | "days_open";

// Note: Name is always shown. The rest can be hidden from the Columns menu.
const COLUMNS: { key: ColumnKey; label: string; width: string }[] = [
	{ key: "department", label: "Department", width: "1.4fr" },
	{ key: "filled", label: "Filled", width: "0.8fr" },
	{ key: "days_open", label: "Days open", width: "0.8fr" },
	// TODO: add Priority (a pill: High red, Medium amber, Low gray), Recruiter and
	// Hiring manager once Job Opening has those fields. The design shows all three.
];

const hidden = ref<ColumnKey[]>([]);
const visible = computed(() => COLUMNS.filter((column) => !hidden.value.includes(column.key)));

const gridTemplate = computed(() =>
	["minmax(12.5rem, 2.2fr)", ...visible.value.map((column) => column.width)].join(" ")
);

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

function text(row: Row, key: ColumnKey): string {
	switch (key) {
		case "department":
			return labelOf(row.department);
		case "filled":
			return row.vacancies ? `${row.filled}/${row.vacancies}` : String(row.filled);
		case "days_open":
			return `${row.days_open}d`;
	}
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
		<DataState
			:loading="openings.pending"
			:refreshing="openings.refreshing"
			:error="openings.error?.message"
			:empty="!openings.data?.rows.length"
			title="No open jobs"
			:description="
				search || department
					? 'No open job matches these filters.'
					: 'Open jobs, filled positions and days open will show here.'
			"
		>
			<template #skeleton>
				<SkeletonTable :columns="[2.2, 1.4, 0.8, 0.8]" :rows="5" />
			</template>
			<div class="flex flex-col gap-2">
				<div class="overflow-x-auto">
					<div class="openings-table">
						<div
							class="grid h-8 items-center border-b border-outline-gray-1 px-2 text-xs text-ink-gray-5"
							:style="{ gridTemplateColumns: gridTemplate }"
						>
							<span>Name</span>
							<span v-for="column in visible" :key="column.key">{{
								column.label
							}}</span>
						</div>
						<div
							v-for="row in openings.data?.rows"
							:key="row.name"
							class="grid h-11 items-center border-b border-outline-gray-1 px-2 text-xs tabular-nums text-ink-gray-7"
							:style="{ gridTemplateColumns: gridTemplate }"
						>
							<span class="truncate text-ink-gray-9">{{ row.title }}</span>
							<template v-for="column in visible" :key="column.key">
								<span
									class="truncate"
									:class="
										column.key === 'days_open' &&
										row.days_open > DAYS_OPEN_WARNING
											? 'text-ink-red-7'
											: ''
									"
								>
									{{ text(row, column.key) }}
								</span>
							</template>
						</div>
					</div>
				</div>
				<Button
					class="mt-1 self-start"
					variant="subtle"
					:route="{ name: 'Jobs' }"
					label="See all job opening →"
				/>
			</div>
		</DataState>
	</SectionCard>
</template>

<style scoped>
.openings-table {
	min-width: 56.25rem;
}
</style>
