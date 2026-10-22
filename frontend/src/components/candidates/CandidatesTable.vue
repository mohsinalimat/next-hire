<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Avatar, Rating } from "frappe-ui";
import TableFooter from "../TableFooter.vue";
import DataTable, { type DataTableColumn } from "../DataTable.vue";
import StatusBadge from "../StatusBadge.vue";
import NextStep from "./NextStep.vue";
import { candidateRoute, type Candidate, type Candidates } from "../../data/candidates";
import { useListCount, usePagedCall } from "../../data/paged";
import { DocType } from "../../constants";
import { relativeTime, shortDate } from "../../data/format";

const props = withDefaults(
	defineProps<{
		/** The page filters, the stage and the sort. */
		params: Record<string, unknown>;
		/** Empty text when nothing matches. */
		emptyTitle: string;
		emptyDescription: string;
		/** Column keys to leave out, for example "role" on a page about one job. */
		hiddenColumns?: string[];
		/** Remembers resized column widths under this key. */
		storageKey?: string;
		/** A checkbox on every row, for bulk actions. Bind `v-model:selection`. */
		selectable?: boolean;
	}>(),
	{ hiddenColumns: () => [], storageKey: "candidates", selectable: false }
);

/** The names of the checked candidates. A new list (filters, search, sort) clears them. */
const selection = defineModel<string[]>("selection", { default: () => [] });

const ALL_COLUMNS: DataTableColumn[] = [
	{ key: "candidate", label: "Candidate", width: "minmax(11.875rem,1.7fr)" },
	{ key: "role", label: "Role", width: "minmax(9.375rem,1.2fr)" },
	{ key: "stage", label: "Status", width: "9.5rem" },
	{ key: "rating", label: "Rating", width: "88px", minWidth: 88, align: "center" },
	{ key: "source", label: "Source", width: "8rem" },
	{ key: "applied", label: "Applied", width: "7rem" },
	{ key: "next_step", label: "Next step", width: "minmax(10.625rem,1.5fr)" },
	{ key: "last_activity", label: "Last activity", width: "7rem" },
	{ key: "owner", label: "Owner", width: "8rem" },
];
const columns = computed(() =>
	ALL_COLUMNS.filter((column) => !props.hiddenColumns.includes(column.key))
);

function rowRoute(row: Candidate) {
	return candidateRoute(row.name);
}

function halfStars(rating: number): number {
	return Math.round(rating * 2) / 2;
}

const pageLength = ref(20);

const candidates = usePagedCall<Candidates>(
	"next_hire.api.candidates.get_candidates",
	() => props.params,
	pageLength
);
// The count does not depend on the sort, so a new sort does not count again.
const count = useListCount(
	"next_hire.api.candidates.get_candidates_count",
	() => ({
		job: props.params.job,
		status: props.params.status,
		search: props.params.search,
		conditions: props.params.conditions,
	}),
	() => candidates.hasMore && !candidates.fetching
);

/** True while the rows for new filters, search or sort are loading. */
const busy = defineModel<boolean>("busy", { default: false });
watch(
	() => candidates.fetching,
	(fetching) => (busy.value = fetching),
	{ immediate: true }
);
/** True once the first rows have loaded. The page loads its slower numbers after that. */
const loaded = defineModel<boolean>("loaded", { default: false });
watch(
	() => candidates.data != null,
	(ready) => ready && (loaded.value = true),
	{ immediate: true }
);

watch(
	() => JSON.stringify(props.params),
	() => (selection.value = [])
);

defineExpose({
	reload: () => Promise.all([candidates.reload(), count.reload()]),
	names: () => (candidates.data?.rows ?? []).map((row) => row.name),
});
</script>

<template>
	<div class="relative flex min-h-0 flex-1 flex-col px-5">
		<DataTable
			v-model:selection="selection"
			:selectable="selectable"
			:columns="columns"
			:rows="candidates.data?.rows ?? []"
			:row-route="rowRoute"
			:row-label="(row: Candidate) => row.applicant_name"
			:row-height="48"
			:storage-key="storageKey"
			min-table-width="71.25rem"
			:loading="candidates.pending"
			:refreshing="candidates.refreshing"
			:error="candidates.error?.message"
			:empty-title="emptyTitle"
			:empty-description="emptyDescription"
		>
			<template #cell="{ column, row }">
				<span v-if="column.key === 'candidate'" class="flex min-w-0 items-center gap-2">
					<Avatar :label="row.applicant_name" size="md" />
					<span class="flex min-w-0 flex-col gap-0.5">
						<span class="truncate font-medium text-ink-gray-9">{{
							row.applicant_name
						}}</span>
						<span v-if="row.designation" class="truncate text-xs text-ink-gray-5">{{
							row.designation
						}}</span>
					</span>
				</span>
				<span v-else-if="column.key === 'role'" class="truncate text-ink-gray-8">
					{{ row.job_title || "—" }}
				</span>
				<StatusBadge
					v-else-if="column.key === 'stage'"
					:doctype="DocType.JOB_APPLICANT"
					:status="row.status"
				/>
				<template v-else-if="column.key === 'rating'">
					<span v-if="row.rating" class="block min-w-0 max-w-full overflow-hidden">
						<Rating
							:model-value="halfStars(row.rating)"
							:max="Math.ceil(halfStars(row.rating))"
							:step="0.5"
							size="sm"
							disabled
							:title="`${halfStars(row.rating)} out of 5`"
							:aria-label="`Rating ${halfStars(row.rating)} out of 5`"
						/>
					</span>
					<span v-else class="text-ink-gray-4">—</span>
				</template>
				<span v-else-if="column.key === 'source'" class="truncate">{{
					row.source || "—"
				}}</span>
				<span v-else-if="column.key === 'applied'" class="whitespace-nowrap tabular-nums">
					{{ shortDate(row.applied_on) }}
				</span>
				<NextStep v-else-if="column.key === 'next_step'" :step="row.next_step" />
				<span v-else-if="column.key === 'last_activity'" class="whitespace-nowrap">
					{{ relativeTime(row.last_activity) }}
				</span>
				<span v-else-if="column.key === 'owner'" class="flex min-w-0 items-center gap-1.5">
					<template v-if="row.owner">
						<Avatar
							:label="row.owner.full_name"
							:image="row.owner.image ?? undefined"
							size="sm"
							theme="blue"
						/>
						<span class="truncate">{{ row.owner.full_name.split(" ")[0] }}</span>
					</template>
					<span v-else class="text-ink-gray-4">—</span>
				</span>
			</template>
		</DataTable>
		<!-- A floating bar over the rows, such as the bulk actions. -->
		<slot />
	</div>

	<TableFooter
		v-if="candidates.data?.rows.length"
		v-model="pageLength"
		:row-count="candidates.data.rows.length"
		:has-more="candidates.hasMore"
		:count="count.count"
		:count-more="count.more"
		:count-loading="count.loading"
		:loading="candidates.loadingMore"
		:busy="candidates.busy"
		@load-more="candidates.loadMore"
		@count-all="count.countAll"
	/>
</template>
