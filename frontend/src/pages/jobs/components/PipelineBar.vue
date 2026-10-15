<script setup lang="ts">
import { computed } from "vue";
import { HoverCard } from "frappe-ui";
import { pipelineColor } from "../utils/pipeline";

const props = defineProps<{
	/** Active statuses in field order. */
	statuses: string[];
	counts: Record<string, number>;
	/** The job, shown at the top of the breakdown. */
	title?: string;
}>();

// Every active status keeps its color, so a segment and its breakdown row match.
const rows = computed(() =>
	props.statuses.map((status, index) => ({
		status,
		count: props.counts[status] ?? 0,
		color: pipelineColor(index),
	}))
);
const segments = computed(() => rows.value.filter((row) => row.count > 0));
const total = computed(() => segments.value.reduce((sum, row) => sum + row.count, 0));
// Stages with no candidates are listed in one line under the breakdown.
const empty = computed(() => rows.value.filter((row) => !row.count).map((row) => row.status));

function share(count: number): string {
	return total.value ? `${Math.round((count / total.value) * 100)}%` : "0%";
}

const label = computed(
	() =>
		segments.value.map((row) => `${row.status}: ${row.count}`).join(", ") ||
		"No active candidates"
);
</script>

<template>
	<span class="flex w-full min-w-0 items-center gap-2.5">
		<HoverCard side="bottom" align="start" :hover-delay="150" :leave-delay="100">
			<template #trigger>
				<span
					class="relative flex h-2 min-w-15 flex-1 cursor-pointer gap-0.5 overflow-hidden rounded-7 bg-surface-gray-2 outline-none transition-[height] duration-150 focus-visible:ring-2 focus-visible:ring-outline-gray-3"
					role="img"
					tabindex="0"
					:aria-label="label"
				>
					<span
						v-for="row in segments"
						:key="row.status"
						:class="row.color"
						:style="{ flex: row.count }"
					/>
				</span>
			</template>
			<template #default>
				<div class="flex w-60 flex-col gap-3 p-2.5">
					<div class="flex flex-col gap-0.5">
						<span
							class="line-clamp-2 text-base font-medium leading-snug text-ink-gray-9"
						>
							{{ title || "Pipeline" }}
						</span>
						<span class="text-xs text-ink-gray-5">
							{{ total }} active {{ total === 1 ? "candidate" : "candidates" }}
						</span>
					</div>
					<span
						v-if="segments.length"
						class="flex h-1.5 gap-0.5 overflow-hidden rounded-7"
						aria-hidden="true"
					>
						<span
							v-for="row in segments"
							:key="row.status"
							:class="row.color"
							:style="{ flex: row.count }"
						/>
					</span>
					<ul v-if="segments.length" class="flex flex-col gap-1.5">
						<li
							v-for="row in segments"
							:key="row.status"
							class="flex items-center gap-2 text-sm"
						>
							<span class="size-2 shrink-0 rounded-full" :class="row.color" />
							<span class="grow truncate text-ink-gray-7">{{ row.status }}</span>
							<span class="tabular-nums font-medium text-ink-gray-9">{{
								row.count
							}}</span>
							<span class="w-9 text-right text-xs tabular-nums text-ink-gray-5">
								{{ share(row.count) }}
							</span>
						</li>
					</ul>
					<p
						v-if="empty.length"
						class="border-t border-outline-gray-1 pt-2 text-xs text-ink-gray-5"
					>
						None in {{ empty.join(", ") }}
					</p>
				</div>
			</template>
		</HoverCard>
		<span class="w-21 shrink-0 whitespace-nowrap text-sm tabular-nums text-ink-gray-8">
			{{ total }} <span class="text-ink-gray-5">active</span>
		</span>
	</span>
</template>
