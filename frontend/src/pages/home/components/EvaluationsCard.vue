<script setup lang="ts">
import { computed } from "vue";
import { Avatar, Badge, Button, TabButtons } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonList from "../../../components/skeleton/SkeletonList.vue";
import { useHomeCall, type Evaluations } from "../utils/api";
import { candidateRoute } from "../../../data/candidates";
import { useQueryState } from "../../../data/query";

type Row = Evaluations["rows"][number];

const evaluations = useHomeCall<Evaluations>("get_evaluations");

const filter = useQueryState<"all" | "waiting" | "ready">("evaluations", "all", [
	"all",
	"waiting",
	"ready",
]);
const tabs = [
	{ label: "All", value: "all" },
	{ label: "Waiting for panel", value: "waiting" },
	{ label: "Ready to decide", value: "ready" },
];

function isReady(row: Row): boolean {
	return row.panel > 0 && row.submitted >= row.panel;
}

const rows = computed(() =>
	(evaluations.data?.rows ?? []).filter(
		(row) => filter.value === "all" || (filter.value === "ready") === isReady(row)
	)
);

const emptyText = computed(() =>
	filter.value === "ready"
		? {
				title: "Nothing to decide",
				description: "Interviews with all feedback in will show here.",
		  }
		: {
				title: "No evaluations",
				description:
					"Interviews of the last 30 days that wait for a decision will show here.",
		  }
);
</script>

<template>
	<SectionCard title="Evaluations" class="min-h-105">
		<template #actions>
			<TabButtons v-model="filter" :options="tabs" />
		</template>
		<DataState
			:loading="evaluations.pending"
			:refreshing="evaluations.refreshing"
			:error="evaluations.error?.message"
			:empty="!rows.length"
			:title="emptyText.title"
			:description="emptyText.description"
		>
			<template #skeleton><SkeletonList :rows="5" lead="avatar" /></template>
			<div class="flex flex-col">
				<div
					v-for="row in rows"
					:key="row.name"
					class="flex items-center gap-3 border-b border-outline-gray-1 p-3 last:border-b-0"
				>
					<Avatar :label="row.applicant_name" size="lg" />
					<span class="flex min-w-0 grow flex-col gap-1">
						<span class="truncate text-base font-medium text-ink-gray-9">{{
							row.applicant_name
						}}</span>
						<span class="truncate text-sm text-ink-gray-6">
							{{ [row.job_title, row.interview_type].filter(Boolean).join(" · ") }}
						</span>
					</span>
					<span
						class="flex w-30 shrink-0 items-center gap-1.5"
						:class="isReady(row) ? 'text-ink-green-7' : 'text-ink-gray-7'"
					>
						<span class="lucide-message-square-text size-4" aria-hidden="true" />
						{{ row.submitted }}/{{ row.panel }} in
					</span>
					<Button
						v-if="isReady(row)"
						theme="green"
						variant="subtle"
						icon-left="lucide-circle-check"
						label="Ready to decide"
						:route="{
							...candidateRoute(row.job_applicant),
							query: { tab: 'evaluation' },
						}"
					/>
					<Badge v-else-if="!row.panel" label="No panel" />
					<Badge v-else theme="amber" label="Waiting for panel" />
				</div>
			</div>
		</DataState>
	</SectionCard>
</template>
