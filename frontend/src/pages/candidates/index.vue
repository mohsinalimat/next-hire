<script setup lang="ts">
import { computed, ref, watch } from "vue";
import {
	Breadcrumbs,
	Button,
	call,
	debounce,
	Dropdown,
	PageHeader,
	Spinner,
	TabButtons,
	TextInput,
} from "frappe-ui";
import ShareCareersButton from "../../components/ShareCareersButton.vue";
import JobMenu from "./components/JobMenu.vue";
import FilterMenu from "../../components/FilterMenu.vue";
import CandidatesTable from "./components/CandidatesTable.vue";
import BoardColumn from "./components/BoardColumn.vue";
import {
	CONDITION_FIELDS,
	SORTS,
	useCandidatesCall,
	type Candidate,
	type SortValue,
	type JobOptions,
	type Stages,
} from "./utils/api";
import { DocType, JOB_APPLICANT_SOURCE, JobApplicantStatus } from "../../constants";
import { setApplicantStatus } from "../../data/applicant";
import { canCreate, canWrite } from "../../data/boot";
import { deskUrl } from "../../data/desk";
import { plural } from "../../data/format";
import { useQueryJson, useQueryState } from "../../data/query";
import {
	useFilterRows,
	type FilterField,
	type FilterOption,
	type FilterRow,
} from "../../data/filters";
import { showError } from "../../data/notify";

const SEARCH_DELAY_MS = 300;

const job = useQueryState("job");
const stage = useQueryState("stage");
const view = useQueryState("view", "list", ["list", "board"]);
const sort = useQueryState<SortValue>(
	"sort",
	"last_activity",
	SORTS.map((option) => option.value)
);

const search = useQueryState("q");
const typed = ref(search.value);
const commitSearch = debounce((value: string) => (search.value = value.trim()), SEARCH_DELAY_MS);
watch(typed, (value) => commitSearch(value));
watch(search, (value) => {
	if (value !== typed.value.trim()) typed.value = value;
});

type SavedRow = [string, string, string];
const savedFilters = useQueryJson<SavedRow[]>("filters", [], isSavedRows);

function isSavedRows(value: unknown): value is SavedRow[] {
	return (
		Array.isArray(value) &&
		value.every(
			(row) =>
				Array.isArray(row) &&
				row.length === 3 &&
				row.every((part) => typeof part === "string")
		)
	);
}
const conditions = ref<FilterRow[]>(toRows(savedFilters.value));

// Only rows with a value are sent, so picking a field or an operator does not reload.
const complete = computed(() =>
	conditions.value
		.filter((row) => row.value)
		.map((row) => [row.field, row.operator, row.value] as SavedRow)
);
watch(complete, (rows) => (savedFilters.value = rows));
// Back and forward change the URL. Load its filters when they differ from the menu.
watch(savedFilters, (rows) => {
	if (JSON.stringify(rows) !== JSON.stringify(complete.value)) conditions.value = toRows(rows);
});

function toRows(rows: SavedRow[]): FilterRow[] {
	return rows.map(([field, operator, value]) => ({ field, operator, value }));
}

const filterRows = useFilterRows(
	{
		q: { value: typed, operator: "like" },
		job: { value: job, operator: "=" },
		stage: { value: stage, operator: "=" },
	},
	conditions
);

const sources = ref<FilterOption[]>([]);
const loadingSources = ref(false);
async function loadSources() {
	if (sources.value.length || loadingSources.value) return;
	loadingSources.value = true;
	try {
		// Job Applicant Source is a small master.
		const rows = await call<{ name: string }[]>("frappe.client.get_list", {
			doctype: JOB_APPLICANT_SOURCE,
			fields: ["name"],
			order_by: "name asc",
			limit_page_length: 100,
		});
		sources.value = rows.map((row) => ({ label: row.name, value: row.name }));
	} catch (error) {
		showError(error, "Could not load the sources");
	} finally {
		loadingSources.value = false;
	}
}

// The filters every call shares. The list adds the stage, a board column its status.
const params = computed(() => ({
	job: job.value || undefined,
	search: search.value || undefined,
	conditions: complete.value.length ? JSON.stringify(complete.value) : undefined,
}));

const stages = useCandidatesCall<Stages>("get_stages", () => params.value);
// From the job menu's own call: the open job count and the jobs it lists.
const jobOptions = ref<JobOptions | null>(null);

const filterFields = computed<FilterField[]>(() => [
	{
		key: "q",
		label: "Name or email",
		control: "text",
		single: true,
		placeholder: "Type a name or email",
		operators: [{ label: "contains", value: "like" }],
	},
	{
		key: "job",
		label: "Job",
		control: "combobox",
		single: true,
		placeholder: "Pick a job",
		operators: [{ label: "is", value: "=" }],
		options: (jobOptions.value?.jobs ?? []).map((row) => ({
			label: row.title,
			value: row.name,
		})),
	},
	{
		key: "stage",
		label: "Stage",
		control: "combobox",
		single: true,
		placeholder: "Pick a stage",
		operators: [{ label: "is", value: "=" }],
		options: (stages.data?.stages ?? []).map((row) => ({
			label: `${row.status} (${row.count})`,
			value: row.status,
		})),
	},
	...CONDITION_FIELDS.map((field) =>
		field.key === "source"
			? { ...field, options: sources.value, loading: loadingSources.value }
			: field
	),
]);
const isList = computed(() => view.value === "list");
const listParams = computed(() => ({
	...params.value,
	status: stage.value || undefined,
	sort: sort.value,
}));

// True while results for the current search, job, filters or sort load: the
// stage counts, or the list rows. The toolbar shows it.
const listBusy = ref(false);
const busy = computed(() => stages.fetching || (isList.value && listBusy.value));

const canAdd = canCreate(DocType.JOB_APPLICANT);
const canMove = canWrite(DocType.JOB_APPLICANT);

const views = [
	{ label: "List", value: "list", iconLeft: "lucide-list" },
	{ label: "Board", value: "board", iconLeft: "lucide-columns-3" },
];
const sortOptions = SORTS.map((option) => ({
	label: option.label,
	onClick: () => (sort.value = option.value),
}));
const sortLabel = computed(() => SORTS.find((option) => option.value === sort.value)?.label);

const jobTitle = computed(
	() => jobOptions.value?.jobs.find((row) => row.name === job.value)?.title ?? job.value
);
const title = computed(() => (job.value ? jobTitle.value : "All Candidates"));
const scope = computed(() => {
	if (job.value) return "One job";
	const total = jobOptions.value?.total;
	return total == null ? "All open jobs" : `All open jobs · ${plural(total, "role")}`;
});
const rejected = computed(
	() => stages.data?.stages.find((row) => row.status === JobApplicantStatus.REJECTED)?.count ?? 0
);

const hasFilters = computed(() => Boolean(search.value || complete.value.length));

// Board columns: every stage the site's Job Applicant status has, in its order with
// Rejected last (the API orders them). A "Stage is …" filter shows only that column.
const columns = computed(() =>
	(stages.data?.stages ?? []).filter((row) => !stage.value || row.status === stage.value)
);

const allStatuses = computed(() => (stages.data?.stages ?? []).map((row) => row.status));
type ColumnHandle = {
	reload: () => void;
	take: (name: string) => Candidate | null;
	put: (row: Candidate) => void;
};
const columnRefs: Record<string, ColumnHandle | null> = {};
function setColumnRef(status: string, element: unknown) {
	columnRefs[status] = element as ColumnHandle | null;
}

// Column counts moved by the board before the server confirms. New stage counts reset them.
const countOffsets = ref<Record<string, number>>({});
watch(
	() => stages.data,
	() => (countOffsets.value = {})
);
function shiftCount(status: string, by: number) {
	countOffsets.value = {
		...countOffsets.value,
		[status]: (countOffsets.value[status] ?? 0) + by,
	};
}

// The candidate whose new stage is being saved. Its card shows a spinner.
const moving = ref<string | null>(null);
// Moves still saving. While one saves, no column loads more (see BoardColumn).
const saving = ref(0);

/**
 * Optimistic move: the card goes to the new column and the counts change at once,
 * then the status is saved. On success nothing more happens. On failure the card
 * goes back to its old place, the counts go back, and the error toast shows.
 */
async function move(candidate: Candidate, from: string, to: string) {
	const source = columnRefs[from];
	const target = columnRefs[to];
	const row = source?.take(candidate.name) ?? candidate;
	target?.put({ ...row, status: to });
	shiftCount(from, -1);
	shiftCount(to, 1);
	moving.value = candidate.name;
	saving.value++;
	try {
		if (await setApplicantStatus(candidate.name, to)) return;
		target?.take(candidate.name);
		source?.put(row);
		shiftCount(from, 1);
		shiftCount(to, -1);
	} finally {
		saving.value--;
		if (moving.value === candidate.name) moving.value = null;
	}
}
</script>

<template>
	<PageHeader>
		<Breadcrumbs :items="[{ label: 'Candidates', route: { name: 'Candidates' } }]" />
		<div class="flex items-center gap-2">
			<ShareCareersButton />
			<Button
				v-if="canAdd"
				variant="solid"
				icon-left="lucide-plus"
				label="Add candidate"
				:href="deskUrl(DocType.JOB_APPLICANT)"
			/>
		</div>
	</PageHeader>

	<div class="flex shrink-0 flex-wrap items-end justify-between gap-4 px-5 pb-4 pt-5">
		<div class="flex min-w-0 flex-col gap-1">
			<h1 class="truncate text-3xl font-semibold text-ink-gray-9">{{ title }}</h1>
			<p class="min-h-4.5 text-sm text-ink-gray-5">
				<template v-if="stages.data">
					{{ scope }} ·
					<span class="text-ink-gray-8">{{ stages.data.active }} active</span>,
					{{ rejected }} rejected
				</template>
			</p>
		</div>
		<div
			class="flex min-w-0 flex-[1_1_40rem] flex-wrap items-center justify-end gap-2 lg:flex-nowrap"
		>
			<TextInput
				v-model="typed"
				placeholder="Search candidates"
				class="min-w-30 flex-[0_1_13.75rem]"
				aria-label="Search candidates"
			>
				<template #suffix>
					<Spinner
						v-if="busy && search"
						class="size-3.5 text-ink-gray-5"
						aria-label="Searching"
					/>
				</template>
				<template #prefix>
					<span class="lucide-search size-3.5 text-ink-gray-5" aria-hidden="true" />
				</template>
			</TextInput>
			<JobMenu v-model="job" @loaded="(options) => (jobOptions = options)" />
			<FilterMenu
				v-model="filterRows"
				:fields="filterFields"
				:busy="busy"
				@open="loadSources"
			/>
			<Dropdown :options="sortOptions" align="end">
				<Button icon-left="lucide-arrow-up-down" :label="`Sort: ${sortLabel}`" />
			</Dropdown>
			<TabButtons v-model="view" :options="views" aria-label="View" />
		</div>
	</div>

	<CandidatesTable
		v-if="isList"
		v-model:busy="listBusy"
		:params="listParams"
		:empty-title="stage ? `No ${stage} candidates` : 'No candidates'"
		:empty-description="
			hasFilters
				? 'No candidate matches these filters.'
				: 'Applications for open jobs will show here.'
		"
	/>

	<div v-else class="min-h-0 flex-1 overflow-x-auto px-5 pb-4 pt-1">
		<div class="flex h-full w-max items-start gap-3">
			<BoardColumn
				v-for="column in columns"
				:key="column.status"
				:ref="(element) => setColumnRef(column.status, element)"
				:status="column.status"
				:count="column.count + (countOffsets[column.status] ?? 0)"
				:params="{ ...params, sort }"
				:draggable="canMove"
				:statuses="allStatuses"
				:moving="moving"
				:saving="saving > 0"
				@drop="move"
			/>
		</div>
	</div>
</template>
