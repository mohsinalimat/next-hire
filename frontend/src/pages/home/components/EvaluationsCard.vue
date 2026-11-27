<script setup lang="ts">
import { computed, ref } from "vue";
import { Badge, Button, TabButtons } from "frappe-ui";
import UserAvatar from "../../../components/UserAvatar.vue";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonList from "../../../components/skeleton/SkeletonList.vue";
import { type Evaluations } from "../utils/api";
import { usePagedCall } from "../../../data/paged";
import { evaluationRoute } from "../utils/routes";
import { useQueryState } from "../../../data/query";
import { isPhone } from "../../../data/screen";

type Row = Evaluations["rows"][number];

const filter = useQueryState<"all" | "waiting" | "ready">("evaluations", "all", [
	"all",
	"waiting",
	"ready",
]);
const tabs = computed(() => [
	{ label: "All", value: "all" },
	{ label: isPhone.value ? "Waiting" : "Waiting for panel", value: "waiting" },
	{ label: isPhone.value ? "Ready" : "Ready to decide", value: "ready" },
]);

const PAGE = 5;
const evaluations = usePagedCall<Evaluations>(
	"next_hire.api.home.get_evaluations",
	() => ({ tab: filter.value }),
	ref(PAGE)
);
const rows = computed(() => evaluations.data?.rows ?? []);

function isReady(row: Row): boolean {
	return row.panel > 0 && row.submitted >= row.panel;
}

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
			<div class="flex max-h-80 flex-col overflow-y-auto">
				<div
					v-for="row in rows"
					:key="row.name"
					class="flex items-center gap-3 border-b border-outline-gray-1 p-3 last:border-b-0"
				>
					<UserAvatar :label="row.applicant_name" size="lg" />
					<span
						class="flex min-w-0 grow flex-col gap-2 sm:flex-row sm:items-center sm:gap-3"
					>
						<span class="flex min-w-0 grow flex-col gap-1">
							<span class="truncate text-base font-medium text-ink-gray-9">{{
								row.applicant_name
							}}</span>
							<span class="truncate text-sm text-ink-gray-6">
								{{
									[row.job_title, row.interview_type].filter(Boolean).join(" · ")
								}}
							</span>
						</span>
						<span class="flex shrink-0 flex-wrap items-center gap-x-3 gap-y-1.5">
							<span
								class="flex shrink-0 items-center gap-1.5 sm:w-30"
								:class="isReady(row) ? 'text-ink-green-7' : 'text-ink-gray-7'"
							>
								<span
									class="lucide-message-square-text size-4"
									aria-hidden="true"
								/>
								{{ row.submitted }}/{{ row.panel }} in
							</span>
							<Button
								v-if="isReady(row)"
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
				<Button
					v-if="evaluations.hasMore"
					variant="ghost"
					label="Load more"
					class="m-2 self-start"
					:loading="evaluations.loadingMore"
					@click="evaluations.loadMore()"
				/>
			</div>
		</DataState>
	</SectionCard>
</template>
