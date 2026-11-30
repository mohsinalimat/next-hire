<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import type { JourneyStep } from "../data/notifications";

const props = defineProps<{ journey: JourneyStep[] }>();

const current = computed(() => props.journey.findIndex((step) => step.state === "current"));
const summary = computed(() => {
	const index = current.value;
	if (index < 0) return "Not started";
	return `Step ${index + 1} of ${props.journey.length} · ${props.journey[index].name}`;
});

const track = ref<HTMLElement | null>(null);
const steps = ref<HTMLElement[]>([]);
onMounted(() => {
	const step = steps.value[current.value];
	if (!track.value || !step) return;
	track.value.scrollLeft = step.offsetLeft - (track.value.clientWidth - step.offsetWidth) / 2;
});
</script>

<template>
	<div class="flex flex-col gap-1.5 rounded border border-outline-gray-1 px-2.5 pb-2 pt-2.5">
		<p class="flex min-w-0 items-center gap-1.5 text-xs">
			<span class="font-medium text-ink-gray-8">Stages</span>
			<span class="truncate text-ink-gray-5">· {{ summary }}</span>
		</p>
		<ol ref="track" class="relative flex overflow-x-auto pb-1" :aria-label="summary">
			<li
				v-for="(step, index) in journey"
				:key="step.name"
				ref="steps"
				class="flex flex-col gap-1"
				:class="index === journey.length - 1 ? 'min-w-20 flex-1' : 'w-20 shrink-0'"
				:aria-current="step.state === 'current' ? 'step' : undefined"
			>
				<span class="flex items-center">
					<span
						v-if="step.state === 'done'"
						class="flex size-3.5 shrink-0 items-center justify-center rounded-full bg-surface-green-7 text-white"
						aria-hidden="true"
					>
						<span class="lucide-check size-2.5" />
					</span>
					<span
						v-else-if="step.state === 'current'"
						class="flex size-3.5 shrink-0 items-center justify-center rounded-full border-2 border-dashed border-outline-green-3 bg-surface-base"
						aria-hidden="true"
					>
						<span class="size-1.5 rounded-full bg-surface-green-7" />
					</span>
					<span
						v-else
						class="size-3.5 shrink-0 rounded-full border border-outline-gray-3 bg-surface-base"
						aria-hidden="true"
					/>
					<span
						v-if="index < journey.length - 1"
						class="mx-1 h-0.5 flex-1 rounded"
						:class="step.state === 'done' ? 'bg-surface-green-7' : 'bg-surface-gray-3'"
					/>
				</span>
				<span
					class="truncate pe-1.5 text-xs"
					:class="
						step.state === 'current'
							? 'font-medium text-ink-gray-9'
							: step.state === 'done'
							? 'text-ink-gray-7'
							: 'text-ink-gray-5'
					"
					:title="step.name"
					>{{ step.name }}</span
				>
			</li>
		</ol>
	</div>
</template>
