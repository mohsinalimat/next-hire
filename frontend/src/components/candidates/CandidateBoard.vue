<script setup lang="ts">
import { computed, ref, watch } from "vue";
import BoardColumn from "./BoardColumn.vue";
import RejectDialog from "./RejectDialog.vue";
import { JobApplicantStatus } from "../../constants";
import { type Candidate, type Stages } from "../../data/candidates";
import { setApplicantStatus } from "../../data/applicant";

const props = withDefaults(
	defineProps<{
		/** The status counts: one column per Job Applicant status, in this order. */
		stages: Stages["stages"];
		/** The filters every column shares, with the sort. */
		params: Record<string, unknown>;
		/** Show only this status's column. Its Move menu still lists every status. */
		stage?: string;
		/** True when the user can move candidates. */
		draggable: boolean;
		/** Show the job on each card. Off on a page about one job. */
		showJob?: boolean;
	}>(),
	{ stage: "", showJob: true }
);

const emit = defineEmits<{ changed: [] }>();

const columns = computed(() =>
	props.stages.filter((row) => !props.stage || row.status === props.stage)
);
const allStatuses = computed(() => props.stages.map((row) => row.status));

type ColumnHandle = {
	reload: () => Promise<void> | void;
	take: (name: string) => Candidate | null;
	put: (row: Candidate) => void;
};
const columnRefs: Record<string, ColumnHandle | null> = {};
function setColumnRef(status: string, element: unknown) {
	columnRefs[status] = element as ColumnHandle | null;
}

const rejectOpen = ref(false);
const rejecting = ref<{ candidate: Candidate; from: string } | null>(null);
function rejected(changed: number) {
	const pending = rejecting.value;
	if (!pending || !changed) return;
	const row = columnRefs[pending.from]?.take(pending.candidate.name) ?? pending.candidate;
	columnRefs[JobApplicantStatus.REJECTED]?.put({ ...row, status: JobApplicantStatus.REJECTED });
	shiftCount(pending.from, -1);
	shiftCount(JobApplicantStatus.REJECTED, 1);
	emit("changed");
}

// Column counts moved by the board before the server confirms. New status counts reset them.
const countOffsets = ref<Record<string, number>>({});
// Bumped when fresh counts arrive: a move that started before them must not roll its
// offsets back over counts that already include or exclude it.
let countsEpoch = 0;
watch(
	() => props.stages,
	() => {
		countOffsets.value = {};
		countsEpoch++;
	}
);
function shiftCount(status: string, by: number) {
	countOffsets.value = {
		...countOffsets.value,
		[status]: (countOffsets.value[status] ?? 0) + by,
	};
}

// Candidates whose new status is being saved. Their cards show a spinner and cannot
// move again until the save ends, so a late failure never rolls back over a newer move.
const moving = ref<string[]>([]);
// Moves still saving. While one saves, no column loads more (see BoardColumn).
const saving = ref(0);

/**
 * Optimistic move: the card goes to the new column and the counts change at once,
 * then the status is saved. On success nothing more happens. On failure the card
 * goes back to its old place, the counts go back, and the error toast shows.
 */
async function move(candidate: Candidate, from: string, to: string) {
	if (moving.value.includes(candidate.name)) return;
	// A rejection needs its reason (and maybe its email): the Reject dialog asks first,
	// and the card moves only once it is rejected.
	if (to === JobApplicantStatus.REJECTED) {
		rejecting.value = { candidate, from };
		rejectOpen.value = true;
		return;
	}
	const source = columnRefs[from];
	const target = columnRefs[to];
	const row = source?.take(candidate.name) ?? candidate;
	target?.put({ ...row, status: to });
	shiftCount(from, -1);
	shiftCount(to, 1);
	const epoch = countsEpoch;
	moving.value = [...moving.value, candidate.name];
	saving.value++;
	try {
		if (await setApplicantStatus(candidate.name, to)) {
			emit("changed");
			return;
		}
		target?.take(candidate.name);
		source?.put(row);
		if (epoch === countsEpoch) {
			shiftCount(from, 1);
			shiftCount(to, -1);
		} else {
			emit("changed");
		}
	} finally {
		saving.value--;
		moving.value = moving.value.filter((name) => name !== candidate.name);
	}
}

/** For a Refresh button: every column shown loads its cards again. */
defineExpose({
	reload: () => Promise.all(columns.value.map((column) => columnRefs[column.status]?.reload())),
});
</script>

<template>
	<div class="min-h-0 flex-1 overflow-x-auto px-5 pb-4 pt-1">
		<div class="flex h-full w-max items-start gap-3">
			<BoardColumn
				v-for="column in columns"
				:key="column.status"
				:ref="(element) => setColumnRef(column.status, element)"
				:status="column.status"
				:count="column.count + (countOffsets[column.status] ?? 0)"
				:params="params"
				:draggable="draggable"
				:statuses="allStatuses"
				:moving="moving"
				:saving="saving > 0"
				:show-job="showJob"
				@drop="move"
			/>
		</div>
	</div>
	<RejectDialog
		v-if="rejecting"
		v-model:open="rejectOpen"
		:names="[rejecting.candidate.name]"
		:applicant-name="rejecting.candidate.applicant_name"
		@done="rejected"
	/>
</template>
