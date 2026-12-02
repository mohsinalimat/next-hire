<script setup lang="ts">
import { computed } from "vue";
import { Badge, Button } from "frappe-ui";
import UserAvatar from "../../../components/UserAvatar.vue";
import type { Evaluations } from "../utils/api";
import { evaluationRoute } from "../utils/routes";

/** One interview waiting for a decision, in the Evaluations widget and its View all. */
const props = defineProps<{ row: Evaluations["rows"][number] }>();

const ready = computed(() => props.row.panel > 0 && props.row.submitted >= props.row.panel);
</script>

<template>
	<!-- The row opens the evaluation through a link under its content; Ready to decide
	     sits above it. -->
	<div
		class="relative flex items-center gap-3 border-b border-outline-gray-1 p-3 last:border-b-0 hover:bg-surface-gray-1"
	>
		<RouterLink
			:to="evaluationRoute(row)"
			class="absolute inset-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-outline-gray-3"
			:aria-label="`Open the evaluation of ${row.applicant_name}`"
		/>
		<UserAvatar :label="row.applicant_name" size="lg" />
		<span class="flex min-w-0 grow flex-col gap-2 sm:flex-row sm:items-center sm:gap-3">
			<span class="flex min-w-0 grow flex-col gap-1">
				<span class="truncate text-base font-medium text-ink-gray-9">{{
					row.applicant_name
				}}</span>
				<span class="truncate text-sm text-ink-gray-6">
					{{ [row.job_title, row.interview_type].filter(Boolean).join(" · ") }}
				</span>
			</span>
			<span class="flex shrink-0 flex-wrap items-center gap-x-3 gap-y-1.5">
				<span
					class="flex shrink-0 items-center gap-1.5 sm:w-30"
					:class="ready ? 'text-ink-green-7' : 'text-ink-gray-7'"
				>
					<span class="lucide-message-square-text size-4" aria-hidden="true" />
					{{ row.submitted }}/{{ row.panel }} in
				</span>
				<Button
					v-if="ready"
					class="relative"
					theme="green"
					variant="subtle"
					icon-left="lucide-circle-check"
					label="Ready to decide"
					:route="evaluationRoute(row)"
				/>
				<Badge v-else-if="!row.panel" label="No panel" />
				<Badge v-else theme="amber" label="Waiting for panel" />
			</span>
		</span>
	</div>
</template>
