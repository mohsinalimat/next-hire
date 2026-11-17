<script setup lang="ts">
import { computed } from "vue";

const props = withDefaults(
	defineProps<{
		value: number;
		max: number;
		target?: number | null;
		/** What the bar shows, for screen readers. */
		label: string;
		/** A thin bar, for a row under a title. */
		thin?: boolean;
	}>(),
	{ target: null, thin: false }
);

const share = (amount: number) => `${Math.min(Math.max(amount / (props.max || 1), 0), 1) * 100}%`;
const over = computed(() => props.target != null && props.value > props.target);
</script>

<template>
	<div
		class="relative w-full rounded-full bg-surface-gray-2"
		:class="thin ? 'h-1.5' : 'h-2.5'"
		role="img"
		:aria-label="label"
	>
		<div
			class="h-full rounded-full"
			:class="over ? 'bg-surface-red-6' : 'bg-surface-blue-6'"
			:style="{ width: share(value) }"
		/>
		<span
			v-if="target != null"
			class="absolute -top-1 w-0.5 rounded-full bg-surface-gray-9"
			:class="thin ? 'h-3.5' : 'h-4'"
			:style="{ left: share(target) }"
			aria-hidden="true"
		/>
	</div>
</template>
