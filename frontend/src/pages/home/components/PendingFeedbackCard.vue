<script setup lang="ts">
import { ref } from "vue";
import { Badge, Button } from "frappe-ui";
import UserAvatar from "../../../components/UserAvatar.vue";
import ConfirmSend from "../../../components/ConfirmSend.vue";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonList from "../../../components/skeleton/SkeletonList.vue";
import { sendReminder, useHomeCall, type PendingFeedback } from "../utils/api";
import { evaluationRoute } from "../utils/routes";
import { plural } from "../../../data/format";
import { boot } from "../../../data/boot";

const feedback = useHomeCall<PendingFeedback>("get_pending_feedback", () => ({ limit: 5 }));
// Remind emails the panel member, so it asks first.
type Row = PendingFeedback["rows"][number];
const remindOpen = ref(false);
const remindRow = ref<Row | null>(null);
function askRemind(row: Row) {
	remindRow.value = row;
	remindOpen.value = true;
}

function late(days: number): string {
	return days > 0 ? `${plural(days, "day")} overdue` : "due today";
}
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
				<!-- The row opens the evaluation through a link under its content. -->
				<div
					v-for="row in feedback.data?.rows"
					:key="`${row.name}-${row.interviewer.user}`"
					class="relative flex items-center gap-2.5 border-b border-outline-gray-1 py-2.5 last:border-b-0"
				>
					<RouterLink
						:to="evaluationRoute(row)"
						class="absolute inset-0"
						:aria-label="`Open the evaluation of ${row.applicant_name}`"
					/>
					<UserAvatar
						:label="row.interviewer.full_name"
						:image="row.interviewer.image ?? undefined"
						size="lg"
						theme="violet"
					/>
					<span class="flex min-w-0 grow flex-col gap-1">
						<span class="truncate text-base text-ink-gray-9">
							<span class="font-medium">{{ row.interviewer.full_name }}</span>
							<span class="text-ink-gray-5"> → {{ row.applicant_name }}</span>
						</span>
						<span class="flex min-w-0 gap-1 text-xs text-ink-gray-5">
							<span class="truncate">{{
								[row.interview_type, row.job_title].filter(Boolean).join(" · ")
							}}</span>
							<span
								class="shrink-0"
								:class="row.days_late > 0 ? 'text-ink-amber-8' : 'text-ink-gray-6'"
								>· {{ late(row.days_late) }}</span
							>
						</span>
					</span>
					<Button
						v-if="feedback.data?.can_remind && row.interviewer.user !== boot.user"
						class="relative shrink-0"
						icon-left="lucide-bell-ring"
						:aria-label="`Remind ${row.interviewer.full_name} about ${row.applicant_name}`"
						@click="askRemind(row)"
					>
						Remind
					</Button>
				</div>
			</div>
		</DataState>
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
