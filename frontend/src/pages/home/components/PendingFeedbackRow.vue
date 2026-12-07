<script setup lang="ts">
import { Button } from "frappe-ui";
import UserAvatar from "../../../components/UserAvatar.vue";
import type { PendingFeedback } from "../utils/api";
import { evaluationRoute } from "../utils/routes";
import { plural } from "../../../data/format";
import { boot } from "../../../data/boot";

/** One feedback a panel member owes, in the Pending feedback widget and its View all. */
const props = defineProps<{
	row: PendingFeedback["rows"][number];
	canRemind: boolean;
}>();
defineEmits<{ remind: [] }>();

function late(days: number): string {
	return days > 0 ? `${plural(days, "day")} overdue` : "due today";
}
</script>

<template>
	<div
		class="relative flex items-center gap-2.5 border-b border-outline-gray-1 py-2.5 last:border-b-0"
	>
		<RouterLink
			:to="evaluationRoute(props.row)"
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
			v-if="canRemind && row.interviewer.user !== boot.user"
			class="relative shrink-0"
			icon-left="lucide-bell-ring"
			:aria-label="`Remind ${row.interviewer.full_name} about ${row.applicant_name}`"
			@click="$emit('remind')"
		>
			Remind
		</Button>
	</div>
</template>
