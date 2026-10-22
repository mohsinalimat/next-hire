<script setup lang="ts">
import { ref } from "vue";
import { Avatar, Badge, Button } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonList from "../../../components/skeleton/SkeletonList.vue";
import { sendReminder, useHomeCall, type PendingFeedback } from "../utils/api";
import { DocType } from "../../../constants";
import { deskUrl } from "../../../data/desk";
import { plural } from "../../../data/format";

const feedback = useHomeCall<PendingFeedback>("get_pending_feedback", () => ({ limit: 5 }));
const reminding = ref<string | null>(null);

async function remind(interview: string, interviewer: string) {
	reminding.value = `${interview}-${interviewer}`;
	try {
		await sendReminder("remind_feedback", { interview, interviewer });
	} finally {
		reminding.value = null;
	}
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
				<!-- The row opens the interview in Desk through a link under its content. -->
				<div
					v-for="row in feedback.data?.rows"
					:key="`${row.name}-${row.interviewer.user}`"
					class="relative flex items-center gap-2.5 border-b border-outline-gray-1 py-2.5 last:border-b-0"
				>
					<a
						:href="deskUrl(DocType.INTERVIEW, row.name)"
						target="_blank"
						rel="noopener"
						class="absolute inset-0"
						:aria-label="`Open the interview with ${row.applicant_name}`"
					/>
					<Avatar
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
						<span class="truncate text-xs text-ink-gray-5">
							{{ [row.interview_type, row.job_title].filter(Boolean).join(" · ") }} ·
							<span
								:class="row.days_late > 0 ? 'text-ink-amber-8' : 'text-ink-gray-6'"
								>{{ late(row.days_late) }}</span
							>
						</span>
					</span>
					<Button
						v-if="feedback.data?.can_remind"
						class="relative shrink-0"
						label="Remind"
						icon-left="lucide-bell-ring"
						:loading="reminding === `${row.name}-${row.interviewer.user}`"
						:disabled="reminding !== null"
						@click="remind(row.name, row.interviewer.user)"
					/>
				</div>
			</div>
		</DataState>
	</SectionCard>
</template>
