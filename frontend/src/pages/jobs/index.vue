<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";
import {
	Badge,
	Breadcrumbs,
	Button,
	debounce,
	Dropdown,
	PageHeader,
	Combobox,
	Select,
	Spinner,
	TextInput,
} from "frappe-ui";
import TableFooter from "../../components/TableFooter.vue";
import DataTable, { type DataTableColumn } from "../../components/DataTable.vue";
import ShareCareersButton from "../../components/ShareCareersButton.vue";
import PipelineBar from "./components/PipelineBar.vue";
import { DAYS_OPEN_ALERT, DAYS_OPEN_WARNING, pipelineColor } from "./utils/pipeline";
import { DocType, JobState } from "../../constants";
import { canCreate } from "../../data/boot";
import { deskUrl } from "../../data/desk";
import { plural, relativeTime } from "../../data/format";
import { jobMeta, useJobsCall, type JobRow, type Jobs, type JobsSummary } from "../../data/jobs";
import { JOB_STATES } from "../../data/status";
import { useQueryState } from "../../data/query";
import { usePagedCall } from "../../data/paged";
import { useFilterRows, type FilterField, type FilterRow } from "../../data/filters";
import FilterMenu from "../../components/FilterMenu.vue";

const SEARCH_DELAY_MS = 300;
const COLUMNS: DataTableColumn[] = [
	{ key: "title", label: "Job", width: "minmax(11rem,1.6fr)" },
	{ key: "state", label: "Status", width: "8rem" },
	{ key: "openings", label: "Openings", width: "8rem" },
	{ key: "pipeline", label: "Pipeline", width: "minmax(12rem,1.4fr)" },
	{ key: "new", label: "New", width: "4rem", align: "right" },
	{ key: "days_open", label: "Days open", width: "6rem", align: "right" },
	{ key: "last_activity", label: "Last activity", width: "minmax(7rem,0.6fr)" },
	{ key: "actions", label: "", width: "3rem", align: "right" },
];
// Select items cannot have an empty value, so "All departments" uses this one.
const ALL_DEPARTMENTS = "__all__";

type Tab = "all" | typeof JobState[keyof typeof JobState];
const DOTS: Record<Tab, string> = {
	all: "bg-surface-gray-10",
	[JobState.PUBLISHED]: "bg-surface-green-7",
	[JobState.NOT_PUBLISHED]: "bg-surface-amber-6",
	[JobState.CLOSED]: "bg-surface-gray-9",
};
const SORTS = [
	{ value: "days_open", label: "Days open" },
	{ value: "newest", label: "Newest" },
	{ value: "title", label: "Title" },
];

const router = useRouter();

const tab = useQueryState<Tab>("state", "all", ["all", ...Object.values(JobState)]);
const search = useQueryState("q");

const typed = ref(search.value);
const commitSearch = debounce((value: string) => (search.value = value.trim()), SEARCH_DELAY_MS);
watch(typed, (value) => commitSearch(value));
watch(search, (value) => {
	if (value !== typed.value.trim()) typed.value = value;
});
const department = useQueryState<string>("department", ALL_DEPARTMENTS);
const sort = useQueryState(
	"sort",
	"days_open",
	SORTS.map((option) => option.value)
);

const departmentFilter = computed({
	get: () => (department.value === ALL_DEPARTMENTS ? "" : department.value),
	set: (value: string) => (department.value = value || ALL_DEPARTMENTS),
});
const menuDrafts = ref<FilterRow[]>([]);
const filterRows = useFilterRows(
	{
		q: { value: typed, operator: "like" },
		department: { value: departmentFilter, operator: "=" },
	},
	menuDrafts
);

const pageLength = ref(20);

const summary = useJobsCall<JobsSummary>("get_summary");
const jobs = usePagedCall<Jobs>(
	"next_hire.api.jobs.get_jobs",
	() => ({
		state: tab.value === "all" ? undefined : tab.value,
		search: search.value || undefined,
		department: department.value === ALL_DEPARTMENTS ? undefined : department.value,
		sort: sort.value,
	}),
	pageLength
);
const canCreateJob = canCreate(DocType.JOB_OPENING);

const filterFields = computed<FilterField[]>(() => [
	{
		key: "q",
		label: "Job title",
		control: "text",
		single: true,
		placeholder: "Type a job title",
		operators: [{ label: "contains", value: "like" }],
	},
	{
		key: "department",
		label: "Department",
		control: "combobox",
		single: true,
		placeholder: "Pick a department",
		operators: [{ label: "is", value: "=" }],
		options: (jobs.data?.departments ?? []).map((name) => ({ label: name, value: name })),
	},
]);

const tabs = computed(() =>
	(["all", JobState.PUBLISHED, JobState.NOT_PUBLISHED, JobState.CLOSED] as Tab[]).map(
		(value) => ({
			value,
			label: value === "all" ? "All jobs" : JOB_STATES[value].label,
		})
	)
);

const subtitle = computed(() => {
	const s = summary.data;
	if (!s) return [];
	const parts = [`${plural(s.openings, "opening")}`];
	if (s.filled != null) parts.push(`${s.filled} filled`);
	if (s.active != null) parts.push(plural(s.active, "active candidate"));
	return parts;
});

const departmentOptions = computed(() => [
	{ label: "All departments", value: ALL_DEPARTMENTS },
	...(jobs.data?.departments ?? []).map((name) => ({ label: name, value: name })),
]);
const sortOptions = SORTS.map((option) => ({
	label: option.label,
	onClick: () => (sort.value = option.value),
}));
const sortLabel = computed(() => SORTS.find((option) => option.value === sort.value)?.label);

function daysTone(job: JobRow): string {
	if (job.state === JobState.CLOSED) return "text-ink-gray-4";
	if (job.days_open >= DAYS_OPEN_ALERT) return "font-medium text-ink-red-7";
	if (job.days_open >= DAYS_OPEN_WARNING) return "font-medium text-ink-amber-8";
	return "text-ink-gray-7";
}

function candidatesRoute(job: JobRow) {
	return { name: "Candidates", query: { job: job.name } };
}

function actions(job: JobRow) {
	return [
		{
			label: "View candidates",
			icon: "lucide-users",
			onClick: () => router.push(candidatesRoute(job)),
		},
		{
			label: "Open in Desk",
			icon: "lucide-external-link",
			onClick: () => window.open(deskUrl(DocType.JOB_OPENING, job.name), "_blank"),
		},
	];
}
</script>

<template>
	<PageHeader>
		<Breadcrumbs :items="[{ label: 'Jobs', route: { name: 'Jobs' } }]" />
		<div class="flex items-center gap-2">
			<ShareCareersButton />
			<Button
				v-if="canCreateJob"
				variant="solid"
				icon-left="lucide-plus"
				label="Create job"
				:href="deskUrl(DocType.JOB_OPENING)"
			/>
		</div>
	</PageHeader>

	<div class="flex shrink-0 flex-wrap items-end justify-between gap-4 px-5 pb-3 pt-5">
		<div class="flex min-w-0 flex-col gap-1">
			<h1 class="text-3xl font-semibold text-ink-gray-9">Jobs</h1>
			<p class="min-h-4.5 text-sm text-ink-gray-5">
				<template v-if="summary.data">
					<span class="text-ink-gray-8"
						>{{ summary.data.tabs.published }} published</span
					>
					<template v-for="part in subtitle" :key="part"> · {{ part }}</template>
				</template>
			</p>
		</div>
		<div
			class="flex min-w-0 flex-[1_1_35rem] flex-wrap items-center justify-end gap-2 lg:flex-nowrap"
		>
			<TextInput
				v-model="typed"
				placeholder="Search jobs"
				class="min-w-30 flex-[0_1_13.75rem]"
				aria-label="Search jobs"
			>
				<template #suffix>
					<Spinner
						v-if="jobs.fetching && search"
						class="size-3.5 text-ink-gray-5"
						aria-label="Searching"
					/>
				</template>
				<template #prefix>
					<span class="lucide-search size-3.5 text-ink-gray-5" aria-hidden="true" />
				</template>
			</TextInput>
			<Select
				v-model="department"
				:options="departmentOptions"
				class="w-40 shrink-0"
				aria-label="Department"
			/>
			<FilterMenu v-model="filterRows" :fields="filterFields" :busy="jobs.fetching" />
			<Combobox
				v-model="tab"
				:options="tabs"
				trigger="button"
				hide-search
				class="w-44 shrink-0"
				aria-label="Status"
			>
				<template #prefix>
					<span class="size-1.5 rounded-full" :class="DOTS[tab]" aria-hidden="true" />
				</template>
				<template #item-prefix="{ item }">
					<span
						class="size-1.5 rounded-full"
						:class="DOTS[(item as { value: Tab }).value]"
						aria-hidden="true"
					/>
				</template>
				<template #item-suffix="{ item }">
					<span v-if="summary.data" class="text-xs tabular-nums text-ink-gray-5">
						{{ summary.data.tabs[(item as { value: Tab }).value] }}
					</span>
				</template>
			</Combobox>
			<Dropdown :options="sortOptions" align="end">
				<Button
					class="shrink-0"
					icon-left="lucide-arrow-up-down"
					:label="`Sort: ${sortLabel}`"
				/>
			</Dropdown>
		</div>
	</div>

	<div
		class="flex shrink-0 flex-wrap items-center gap-x-4 gap-y-1 px-5 pb-2 text-xs text-ink-gray-5"
	>
		<span>Pipeline:</span>
		<span
			v-for="(status, index) in jobs.data?.statuses"
			:key="status"
			class="flex items-center gap-1.5"
		>
			<span class="size-2 rounded-1" :class="pipelineColor(index)" />{{ status }}
		</span>
	</div>

	<div class="flex min-h-0 flex-1 flex-col px-5">
		<DataTable
			:columns="COLUMNS"
			:rows="jobs.data?.rows ?? []"
			:row-route="candidatesRoute"
			row-class="min-h-14"
			:skeleton-row-height="56"
			storage-key="jobs"
			min-table-width="61.25rem"
			:loading="jobs.pending"
			:refreshing="jobs.refreshing"
			:error="jobs.error?.message"
			empty-title="No jobs"
			:empty-description="
				search || department !== ALL_DEPARTMENTS
					? 'No job matches these filters.'
					: 'Jobs you recruit for will show here.'
			"
		>
			<template #cell="{ column, row: job }">
				<span v-if="column.key === 'title'" class="flex min-w-0 flex-col gap-1">
					<span class="truncate font-medium text-ink-gray-9">{{ job.title }}</span>
					<span class="truncate text-xs text-ink-gray-5">{{
						jobMeta(job) || "No department"
					}}</span>
				</span>
				<Badge
					v-else-if="column.key === 'state'"
					:theme="JOB_STATES[job.state].theme"
					:label="JOB_STATES[job.state].label"
				/>
				<span v-else-if="column.key === 'openings'" class="flex flex-col gap-1.5">
					<span class="text-sm tabular-nums text-ink-gray-8">
						{{ job.filled ?? "—" }}
						<span class="text-ink-gray-5">{{
							job.vacancies ? `of ${job.vacancies} filled` : "filled"
						}}</span>
					</span>
					<span
						v-if="job.vacancies"
						class="block h-1 w-18 overflow-hidden rounded-7 bg-surface-gray-2"
					>
						<span
							class="block h-full bg-surface-green-7"
							:style="{
								width: `${Math.min(
									100,
									Math.round(((job.filled ?? 0) / job.vacancies) * 100)
								)}%`,
							}"
						/>
					</span>
				</span>
				<template v-else-if="column.key === 'pipeline'">
					<PipelineBar
						v-if="job.pipeline"
						:statuses="jobs.data?.statuses ?? []"
						:counts="job.pipeline"
						:title="job.title"
					/>
					<span v-else class="text-ink-gray-4">—</span>
				</template>
				<template v-else-if="column.key === 'new'">
					<Badge v-if="job.new" theme="blue" :label="job.new" class="tabular-nums" />
					<span v-else class="text-ink-gray-4">–</span>
				</template>
				<span
					v-else-if="column.key === 'days_open'"
					class="tabular-nums"
					:class="daysTone(job)"
				>
					{{ job.days_open }}d
				</span>
				<span v-else-if="column.key === 'last_activity'" class="whitespace-nowrap text-sm">
					{{ relativeTime(job.last_activity) }}
				</span>
				<span v-else-if="column.key === 'actions'" class="relative">
					<Dropdown :options="actions(job)" align="end">
						<Button variant="ghost" :aria-label="`More actions for ${job.title}`">
							<span class="lucide-ellipsis size-4" aria-hidden="true" />
						</Button>
					</Dropdown>
				</span>
			</template>
		</DataTable>
	</div>

	<TableFooter
		v-if="jobs.data?.rows.length"
		v-model="pageLength"
		:row-count="jobs.data.rows.length"
		:total-count="jobs.data.total"
		:loading="jobs.loadingMore"
		:busy="jobs.busy"
		@load-more="jobs.loadMore"
	/>
</template>
