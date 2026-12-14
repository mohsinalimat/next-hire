<script setup lang="ts">
import DebouncedInput from "../../../components/DebouncedInput.vue";
import SortControl from "../../../components/SortControl.vue";
import PhoneToolbar from "../../../components/PhoneToolbar.vue";
import RefreshButton from "../../../components/RefreshButton.vue";
import { useSort } from "../../../data/sort";
import { computed, ref } from "vue";
import { Button, Combobox, TabButtons } from "frappe-ui";
import CandidatesTable from "../../../components/candidates/CandidatesTable.vue";
import CandidateBoard from "../../../components/candidates/CandidateBoard.vue";
import ExportDialog from "../../../components/ExportDialog.vue";
import {
	CANDIDATE_COLUMNS,
	SORTS,
	useCandidatesCall,
	type Stages,
} from "../../../data/candidates";
import { DocType } from "../../../constants";
import { canExport, canWrite } from "../../../data/boot";
import { useQueryState } from "../../../data/query";

const props = defineProps<{
	job: string;
	refreshJob: () => Promise<unknown>;
}>();

// Combobox items cannot have an empty value, so "All" (no status filter) uses this one.
const ALL = "__all__";

const view = useQueryState("view", "board", ["list", "board"]);
const status = useQueryState("status");
const { sort, order } = useSort(SORTS, "last_activity");
const search = useQueryState("q");

const params = computed(() => ({
	job: props.job,
	search: search.value || undefined,
}));
const stages = useCandidatesCall<Stages>("get_stages", () => params.value);

const statusOptions = computed(() => [
	{
		label: "All",
		value: ALL,
		count: stages.data?.stages.reduce((total, row) => total + row.count, 0),
	},
	...(stages.data?.stages ?? []).map((row) => ({
		label: row.status,
		value: row.status,
		count: row.count,
	})),
]);
const statusFilter = computed({
	get: () => status.value || ALL,
	set: (value: string) => (status.value = value === ALL ? "" : value),
});

const isList = computed(() => view.value === "list");
const listParams = computed(() => ({
	...params.value,
	status: status.value || undefined,
	sort: sort.value,
	order: order.value,
}));
const listBusy = ref(false);
const busy = computed(() => stages.fetching || (isList.value && listBusy.value));

const views = [
	{ label: "List", value: "list", iconLeft: "lucide-list" },
	{ label: "Board", value: "board", iconLeft: "lucide-columns-3" },
];
const canMove = canWrite(DocType.JOB_APPLICANT);
const candidatesRoute = computed(() => ({ name: "Candidates", query: { job: props.job } }));

/** The list or the board on screen, for Refresh. */
const shown = ref<{ reload: () => Promise<unknown> } | null>(null);

// Export: a dialog for the file type and fields, with the list's filters and sort.
const exportOpen = ref(false);
const exporting = ref(false);
const canExportList = canExport(DocType.JOB_APPLICANT);
const EXPORT_COLUMNS = CANDIDATE_COLUMNS.map((column) => column.key).filter(
	(key) => key !== "role"
);

/** Refresh: the job's summary, the counts per status and the list or board on screen. */
function refresh() {
	return Promise.all([props.refreshJob(), stages.reload(), shown.value?.reload()]);
}

function changed() {
	return Promise.all([props.refreshJob(), stages.reload()]);
}
</script>

<template>
	<div class="flex shrink-0 flex-wrap items-center justify-between gap-3 px-5 pb-3 pt-4">
		<Button
			variant="ghost"
			icon-right="lucide-arrow-up-right"
			label="View in Candidates"
			:route="candidatesRoute"
		/>
		<div class="flex min-w-0 flex-wrap items-center justify-end gap-2 max-sm:w-full">
			<PhoneToolbar :active="Boolean(status)">
				<template #start>
					<RefreshButton :refresh="refresh" />
					<TabButtons v-model="view" :options="views" aria-label="View" />
				</template>
				<DebouncedInput
					v-model="search"
					icon
					:loading="busy && Boolean(search)"
					placeholder="Search candidates"
					class="w-50"
				/>
				<template #more>
					<Combobox
						v-model="statusFilter"
						:options="statusOptions"
						trigger="button"
						hide-search
						class="w-48 shrink-0"
						aria-label="Status"
					>
						<template #item-suffix="{ item }">
							<span
								v-if="(item as { count?: number }).count != null"
								class="ms-auto shrink-0 text-sm tabular-nums text-ink-gray-6"
								>{{ (item as { count?: number }).count }}</span
							>
						</template>
					</Combobox>
					<SortControl v-model:sort="sort" v-model:order="order" :options="SORTS" />
					<Button
						v-if="isList && canExportList"
						icon="lucide-share"
						tooltip="Export"
						aria-label="Export"
						:loading="exporting"
						@click="exportOpen = true"
					/>
				</template>
			</PhoneToolbar>
		</div>
	</div>

	<div class="flex min-h-0 flex-1 flex-col max-sm:h-[calc(100dvh-3rem)] max-sm:flex-none">
		<CandidatesTable
			v-if="isList"
			ref="shown"
			v-model:busy="listBusy"
			:params="listParams"
			:hidden-columns="['role']"
			storage-key="job-candidates"
			:empty-title="status ? `No ${status} candidates` : 'No active candidates'"
			:empty-description="
				search
					? 'No candidate matches this search.'
					: 'Applications for this job will show here.'
			"
		/>

		<CandidateBoard
			v-else
			ref="shown"
			:stages="stages.data?.stages ?? []"
			:params="{ ...params, sort, order }"
			:stage="status"
			:draggable="canMove"
			:show-job="false"
			@changed="changed"
		/>
	</div>
	<ExportDialog
		v-if="canExportList"
		v-model:open="exportOpen"
		v-model:busy="exporting"
		list="candidates"
		:params="listParams"
		:columns="EXPORT_COLUMNS"
	/>
</template>
