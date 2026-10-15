<script setup lang="ts">
import { ref, watch } from "vue";
import { Avatar, Rating } from "frappe-ui";
import TableFooter from "../../../components/TableFooter.vue";
import DataTable, { type DataTableColumn } from "../../../components/DataTable.vue";
import StatusBadge from "../../../components/StatusBadge.vue";
import NextStep from "./NextStep.vue";
import { type Candidate, type Candidates } from "../utils/api";
import { usePagedCall } from "../../../data/paged";
import { DocType } from "../../../constants";
import { deskUrl } from "../../../data/desk";
import { relativeTime, shortDate } from "../../../data/format";

const props = defineProps<{
	/** The page filters, the stage and the sort. */
	params: Record<string, unknown>;
	/** Empty text when nothing matches. */
	emptyTitle: string;
	emptyDescription: string;
}>();

const COLUMNS: DataTableColumn[] = [
	{ key: "candidate", label: "Candidate", width: "minmax(11.875rem,1.7fr)" },
	{ key: "role", label: "Role", width: "minmax(9.375rem,1.2fr)" },
	{ key: "stage", label: "Stage", width: "9.5rem" },
	{ key: "rating", label: "Rating", width: "88px", minWidth: 88 },
	{ key: "source", label: "Source", width: "8rem" },
	{ key: "applied", label: "Applied", width: "7rem" },
	{ key: "next_step", label: "Next step", width: "minmax(10.625rem,1.5fr)" },
	{ key: "last_activity", label: "Last activity", width: "7rem" },
	{ key: "owner", label: "Owner", width: "8rem" },
];
// ListView treats a string as an app route unless it is a full URL, and the
// candidate opens in Desk until the candidate page exists.
function rowRoute(row: Candidate): string {
	return window.location.origin + deskUrl(DocType.JOB_APPLICANT, row.name);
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

/** True while the rows for new filters, search or sort are loading. */
const busy = defineModel<boolean>("busy", { default: false });
watch(
	() => candidates.fetching,
	(fetching) => (busy.value = fetching),
	{ immediate: true }
);
</script>

<template>
	<div class="flex min-h-0 flex-1 flex-col px-5">
		<DataTable
			:columns="COLUMNS"
			:rows="candidates.data?.rows ?? []"
			:row-route="rowRoute"
			:row-label="(row: Candidate) => row.applicant_name"
			storage-key="candidates"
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
	</div>

	<TableFooter
		v-if="candidates.data?.rows.length"
		v-model="pageLength"
		:row-count="candidates.data.rows.length"
		:total-count="candidates.data.total"
		:loading="candidates.loadingMore"
		:busy="candidates.busy"
		@load-more="candidates.loadMore"
	/>
</template>
