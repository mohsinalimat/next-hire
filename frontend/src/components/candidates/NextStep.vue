<script setup lang="ts">
import { computed } from "vue";
import type { NextStep } from "../../data/candidates";
import { weekdayDate } from "../../data/format";

const props = defineProps<{ step: NextStep | null }>();

const text = computed(() => {
	const step = props.step;
	if (!step) return null;
	if (step.kind === "offer") return "Waiting for offer reply";
	if (step.kind === "feedback")
		return ["Feedback pending", step.label].filter(Boolean).join(" · ");
	return [step.label || "Interview", step.date && weekdayDate(step.date)]
		.filter(Boolean)
		.join(" · ");
});
</script>

<template>
	<span
		v-if="text"
		class="flex min-w-0 items-center gap-1.5"
		:class="step?.kind === 'feedback' ? 'text-ink-amber-8' : 'text-ink-gray-7'"
	>
		<span
			v-if="step?.kind === 'feedback'"
			class="size-1.5 shrink-0 rounded-full bg-surface-amber-6"
			aria-hidden="true"
		/>
		<span class="truncate" :title="text">{{ text }}</span>
	</span>
	<span v-else class="text-ink-gray-4">—</span>
</template>
