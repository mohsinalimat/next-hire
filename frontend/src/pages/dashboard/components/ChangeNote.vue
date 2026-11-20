<script setup lang="ts">
import { computed } from "vue";

const props = defineProps<{
	/** Percent change from the previous period. Null when there is nothing to compare with. */
	change: number | null;
	caption: string;
	/** A drop is good news, for example a shorter time to hire. */
	negativeIsBetter?: boolean;
	/** Printed after the number. A rate changes in points, not percent. */
	unit?: string;
}>();

const tone = computed(() => {
	if (!props.change) return "text-ink-gray-6";
	const good = props.negativeIsBetter ? props.change < 0 : props.change > 0;
	return good ? "text-ink-green-7" : "text-ink-red-7";
});

const arrow = computed(() => {
	if (!props.change) return "";
	return props.change > 0 ? "↑" : "↓";
});
</script>

<template>
	<span class="flex items-center gap-1 whitespace-nowrap text-xs text-ink-gray-6">
		<span :class="tone">
			<template v-if="change == null">—</template>
			<template v-else>{{ arrow }} {{ Math.abs(change) }}{{ unit ?? "%" }}</template>
		</span>
		<span>{{ caption }}</span>
	</span>
</template>
