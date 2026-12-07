<script setup lang="ts">
import { computed, ref } from "vue";
import { Badge, Button } from "frappe-ui";
import ConfirmSend from "../../../components/ConfirmSend.vue";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonList from "../../../components/skeleton/SkeletonList.vue";
import PendingFeedbackRow from "./PendingFeedbackRow.vue";
import ViewAllDialog from "./ViewAllDialog.vue";
import { API, sendReminder, useHomeCall, type PendingFeedback } from "../utils/api";

const PAGE = 5;
const feedback = useHomeCall<PendingFeedback>("get_pending_feedback", () => ({ limit: PAGE }));
// Remind emails the panel member, so it asks first.
type Row = PendingFeedback["rows"][number];
const remindOpen = ref(false);
const remindRow = ref<Row | null>(null);
function askRemind(row: Row) {
	remindRow.value = row;
	remindOpen.value = true;
}

// View all: the dialog mounts on the first open, and its call goes out then.
const more = computed(() => (feedback.data?.total ?? 0) - (feedback.data?.rows.length ?? 0));
const viewAll = ref(false);
const viewAllUsed = ref(false);
function openViewAll() {
	viewAllUsed.value = viewAll.value = true;
}
// One interview has a row for each panel member who owes feedback.
const rowKey = (row: Row) => `${row.name}-${row.interviewer.user}`;
</script>

<template>
	<SectionCard title="Pending feedback">
		<template v-if="feedback.data?.overdue" #badge>
			<Badge theme="red" :label="`${feedback.data.overdue} overdue`" />
		</template>
		<template v-if="feedback.data?.avg_days_to_submit != null" #actions>
			<span class="text-xs text-ink-gray-5">
				Avg {{ feedback.data.avg_days_to_submit }} days to submit
			</span>
		</template>
		<DataState
			:loading="feedback.pending"
			:refreshing="feedback.refreshing"
			:error="feedback.error?.message"
			:empty="!feedback.data?.rows.length"
			title="No feedback pending"
			description="Interviewers who still owe feedback for a past interview will show here."
		>
			<template #skeleton><SkeletonList :rows="4" lead="avatar" /></template>
			<div class="flex flex-col">
				<PendingFeedbackRow
					v-for="row in feedback.data?.rows"
					:key="rowKey(row)"
					:row="row"
					:can-remind="Boolean(feedback.data?.can_remind)"
					@remind="askRemind(row)"
				/>
				<Button
					v-if="more > 0"
					variant="ghost"
					:label="`View all ${feedback.data?.total}`"
					class="mt-2 self-start"
					@click="openViewAll"
				/>
			</div>
		</DataState>
		<ViewAllDialog
			v-if="viewAllUsed"
			v-model:open="viewAll"
			title="Pending feedback"
			:description="feedback.data?.overdue ? `${feedback.data.overdue} overdue` : undefined"
			:method="API + 'get_pending_feedback'"
			:row-key="rowKey"
			empty-title="No feedback pending"
		>
			<template #row="{ row }">
				<PendingFeedbackRow
					:row="row"
					:can-remind="Boolean(feedback.data?.can_remind)"
					@remind="askRemind(row)"
				/>
			</template>
		</ViewAllDialog>
		<ConfirmSend
			v-if="remindRow"
			v-model:open="remindOpen"
			:title="`Remind ${remindRow.interviewer.full_name}?`"
			:message="`This emails the feedback reminder to ${remindRow.interviewer.full_name} about ${remindRow.applicant_name}'s interview. They can get one a day at most.`"
			:send="
				() =>
					sendReminder('remind_feedback', {
						interview: remindRow!.name,
						interviewer: remindRow!.interviewer.user,
					})
			"
		/>
	</SectionCard>
</template>
