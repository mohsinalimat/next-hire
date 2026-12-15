<script setup lang="ts">
import { computed, ref } from "vue";
import { Button, Dialog } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonList from "../../../components/skeleton/SkeletonList.vue";
import { useCachedCall } from "../../../data/call";
import { relativeTime } from "../../../data/format";
import type { HistoryEntry, JobTimeline, TimelineStep } from "../utils/api";

const props = defineProps<{ job: string }>();

const timeline = useCachedCall<JobTimeline>("next_hire.api.jobs.get_job_timeline", () => ({
	name: props.job,
}));
const steps = computed(() => timeline.data?.steps ?? []);

const historyOpen = ref(false);
const history = computed(() => timeline.data?.history ?? []);
const QUOTED: HistoryEntry["event"][] = ["Sent back", "Approved", "Rejected"];
const EVENT_DOTS: Record<HistoryEntry["event"], string> = {
	Requested: "bg-surface-blue-6",
	Reopened: "bg-surface-blue-6",
	"Sent back": "bg-surface-amber-6",
	Approved: "bg-surface-green-7",
	Opened: "bg-surface-green-7",
	Rejected: "bg-surface-red-7",
	Closed: "bg-surface-gray-6",
	"Asked if still needed": "bg-surface-gray-6",
	"Confirmed still needed": "bg-surface-gray-6",
};

const DOTS: Record<TimelineStep["state"], string> = {
	done: "bg-surface-green-7",
	current: "bg-surface-blue-6",
	upcoming: "border border-outline-gray-3 bg-surface-gray-1",
	sent_back: "bg-surface-amber-6",
	rejected: "bg-surface-red-7",
};

function byline(step: TimelineStep | HistoryEntry): string {
	return [step.person?.full_name, step.at ? relativeTime(step.at) : null]
		.filter(Boolean)
		.join(" · ");
}
</script>

<template>
	<SectionCard
		title="Timeline"
		:subtitle="
			timeline.data?.next
				? `Next: ${timeline.data.next}.`
				: 'Where the job stands, step by step.'
		"
	>
		<template v-if="history.length" #actions>
			<Button
				variant="ghost"
				icon="lucide-history"
				tooltip="History"
				aria-label="Approval history"
				@click="historyOpen = true"
			/>
		</template>
		<DataState
			:loading="timeline.pending"
			:refreshing="timeline.refreshing"
			:error="timeline.error?.message"
			:empty="!steps.length"
			title="No history yet"
		>
			<template #skeleton><SkeletonList :rows="3" /></template>
			<ol class="flex flex-col">
				<li v-for="(step, index) in steps" :key="step.key" class="flex gap-3">
					<div class="flex w-5 shrink-0 flex-col items-center">
						<span
							v-if="step.state === 'current'"
							class="mt-0.5 flex size-5 items-center justify-center rounded-full bg-surface-blue-2"
						>
							<span class="size-2.5 rounded-full" :class="DOTS[step.state]" />
						</span>
						<span
							v-else
							class="mt-1.5 size-2.5 rounded-full"
							:class="DOTS[step.state]"
						/>
						<span
							v-if="index < steps.length - 1"
							class="my-1 w-px flex-1 bg-surface-gray-3"
							aria-hidden="true"
						/>
					</div>
					<div class="flex min-w-0 flex-1 flex-col gap-0.5 pb-4">
						<p
							class="text-base font-medium"
							:class="
								step.state === 'upcoming' ? 'text-ink-gray-5' : 'text-ink-gray-9'
							"
						>
							{{ step.title }}
						</p>
						<p v-if="byline(step)" class="text-sm text-ink-gray-6">
							{{ byline(step) }}
						</p>
						<p
							v-if="step.note"
							class="text-p-sm"
							:class="
								step.state === 'current' ? 'text-ink-gray-6' : 'text-ink-gray-8'
							"
						>
							{{
								step.key === "decision" && step.state !== "current"
									? `“${step.note}”`
									: step.note
							}}
						</p>
					</div>
				</li>
			</ol>
		</DataState>
	</SectionCard>

	<Dialog v-model:open="historyOpen" title="History" size="lg">
		<Dialog.Description class="-mt-2 text-p-base text-ink-gray-6">
			Every approval event on this job, newest first.
		</Dialog.Description>
		<ul class="flex max-h-[60vh] flex-col gap-3 overflow-y-auto" aria-label="Approval history">
			<li v-for="entry in history" :key="entry.name" class="flex gap-3">
				<span
					class="mt-1.5 size-2 shrink-0 rounded-full"
					:class="EVENT_DOTS[entry.event] ?? 'bg-surface-gray-6'"
					aria-hidden="true"
				/>
				<div class="flex min-w-0 flex-1 flex-col gap-0.5">
					<p class="text-base text-ink-gray-9">
						{{ entry.title }}
						<span class="text-sm text-ink-gray-6">· {{ byline(entry) }}</span>
					</p>
					<p v-if="entry.note" class="text-p-sm text-ink-gray-8">
						{{ QUOTED.includes(entry.event) ? `“${entry.note}”` : entry.note }}
					</p>
					<p
						v-for="line in entry.changes?.split('\n') ?? []"
						:key="line"
						class="text-p-sm text-ink-gray-6"
					>
						{{ line }}
					</p>
				</div>
			</li>
		</ul>
	</Dialog>
</template>
