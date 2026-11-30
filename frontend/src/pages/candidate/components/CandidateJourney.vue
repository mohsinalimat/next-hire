<script setup lang="ts">
import { computed, useTemplateRef, watch } from "vue";
import { daysAgo, shortDate } from "../../../data/format";
import type { Journey } from "../utils/api";

const props = defineProps<{
	journey: Journey;
	applied: string;
}>();

const day = computed(() => Math.max(daysAgo(props.applied), 0) + 1);
function line(exists: boolean, reached: boolean): string {
	if (!exists) return "bg-transparent";
	return reached ? "bg-surface-green-7" : "bg-surface-gray-3";
}

const steps = computed(() =>
	props.journey.map((step, index, all) => ({
		...step,
		before: line(index > 0, step.state !== "upcoming"),
		after: line(index < all.length - 1, all[index + 1]?.state !== "upcoming"),
	}))
);
const reached = computed(() => props.journey.filter((step) => step.state !== "upcoming").length);

const track = useTemplateRef<HTMLElement>("track");
watch(
	track,
	() => {
		const box = track.value;
		const current = box?.querySelector<HTMLElement>("[data-current]");
		if (!box || !current || box.scrollWidth <= box.clientWidth) return;
		box.scrollLeft = current.offsetLeft - (box.clientWidth - current.offsetWidth) / 2;
	},
	{ flush: "post" }
);
</script>

<template>
	<section class="flex min-w-0 flex-col gap-4 px-5 py-4">
		<div class="flex flex-wrap items-baseline justify-between gap-2">
			<h2 class="text-lg font-medium text-ink-gray-9">Candidate journey</h2>
			<p class="text-sm text-ink-gray-6">
				<template v-if="journey.length"
					>Stage <span class="text-ink-gray-9">{{ reached }}</span> of
					{{ journey.length }} ·
				</template>
				Day <span class="text-ink-gray-9">{{ day }}</span> since applied
			</p>
		</div>
		<p v-if="!journey.length" class="text-sm text-ink-gray-6">This job has no stages yet.</p>
		<div v-else ref="track" class="relative overflow-x-auto pb-1">
			<ol
				class="grid min-w-full"
				:style="{ gridTemplateColumns: `repeat(${steps.length}, minmax(5.25rem, 1fr))` }"
			>
				<li
					v-for="step in steps"
					:key="step.name"
					class="flex flex-col items-center gap-1.5 text-center"
					:data-current="step.state === 'current' || undefined"
				>
					<span class="flex w-full items-center">
						<span class="h-0.5 flex-1" :class="step.before" />
						<span
							v-if="step.state === 'current'"
							class="flex size-5 shrink-0 items-center justify-center rounded-full border-2 border-dashed border-outline-green-3 bg-surface-base"
							aria-hidden="true"
						>
							<span class="size-2 rounded-full bg-surface-green-7" />
						</span>
						<span
							v-else-if="step.state === 'done'"
							class="flex size-5 shrink-0 items-center justify-center rounded-full bg-surface-green-7 text-white"
							aria-hidden="true"
						>
							<span class="lucide-check size-3" />
						</span>
						<span
							v-else
							class="size-5 shrink-0 rounded-full border-2 border-outline-gray-2 bg-surface-base"
							aria-hidden="true"
						/>
						<span class="h-0.5 flex-1" :class="step.after" />
					</span>
					<span class="text-xs tabular-nums text-ink-gray-5">{{
						step.on ? shortDate(step.on) : "—"
					}}</span>
					<span
						class="px-1 text-sm"
						:class="
							step.state === 'current'
								? 'font-medium text-ink-green-7'
								: step.state === 'upcoming'
								? 'text-ink-gray-5'
								: 'text-ink-gray-8'
						"
					>
						{{ step.name }}
						<span v-if="step.state === 'current'" class="sr-only">(current)</span>
						<span v-else-if="step.state === 'upcoming'" class="sr-only"
							>(not reached)</span
						>
					</span>
				</li>
			</ol>
		</div>
	</section>
</template>
