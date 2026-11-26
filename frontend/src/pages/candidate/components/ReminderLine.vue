<script setup lang="ts">
import { computed } from "vue";
import { plural, shortDate } from "../../../data/format";
import type { Reminders } from "../utils/api";

const props = defineProps<{ reminders: Reminders | null }>();
const emit = defineEmits<{ read: [reminders: Reminders] }>();

/** "Reminded 2 times, last on Nov 26". */
const label = computed(() => {
	const reminders = props.reminders;
	if (!reminders) return "";
	const times = reminders.count === 1 ? "once" : plural(reminders.count, "time");
	return `Reminded ${times}, last on ${shortDate(reminders.last)}`;
});
</script>

<template>
	<!-- The last reminder opens for users who may read the candidate's emails. -->
	<button
		v-if="reminders?.email"
		type="button"
		class="self-start truncate text-sm text-ink-gray-5 underline-offset-2 hover:text-ink-gray-8 hover:underline focus-visible:underline focus-visible:outline-none"
		title="Open the last reminder"
		@click="emit('read', reminders)"
	>
		{{ label }}
	</button>
	<span v-else-if="reminders" class="truncate text-sm text-ink-gray-5">{{ label }}</span>
</template>
