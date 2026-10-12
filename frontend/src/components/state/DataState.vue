<script setup lang="ts">
import { computed } from "vue";
import { Spinner } from "frappe-ui";
import EmptyState from "./EmptyState.vue";

const props = defineProps<{
	/** No data yet. Shows the skeleton, pulsing. */
	loading?: boolean;
	/**
	 * New data is loading and the old data is still shown. The content dims under a
	 * spinner, so the card keeps its height. An empty or failed card pulses instead.
	 */
	refreshing?: boolean;
	/** Loaded, but there is nothing to show. Shows the skeleton faded, with the message on top. */
	empty?: boolean;
	/** Message title when empty. */
	title: string;
	/** Message detail when empty. */
	description?: string;
	/** The data did not load. Shows the skeleton faded, with this message on top. */
	error?: string | null;
}>();

defineSlots<{
	/** Placeholder shaped like the real content: list, table, chart or stats. */
	skeleton: () => unknown;
	/** The real content. */
	default: () => unknown;
}>();

const showSkeleton = computed(() => props.loading || props.empty || Boolean(props.error));
const pulsing = computed(() => props.loading || (showSkeleton.value && props.refreshing));
</script>

<template>
	<div v-if="showSkeleton" class="relative min-h-0 flex-1" :aria-busy="pulsing">
		<div
			aria-hidden="true"
			class="pointer-events-none select-none"
			:class="pulsing ? 'motion-safe:animate-pulse' : 'opacity-70'"
		>
			<slot name="skeleton" />
		</div>
		<span v-if="pulsing" role="status" class="sr-only">Loading</span>
		<EmptyState v-else-if="error" title="Could not load this report" :description="error" />
		<EmptyState v-else :title="title" :description="description" />
	</div>
	<div v-else class="relative flex min-h-0 flex-1 flex-col" :aria-busy="refreshing">
		<div
			class="flex min-h-0 flex-1 flex-col transition-opacity"
			:class="refreshing ? 'opacity-40' : ''"
		>
			<slot />
		</div>
		<span
			v-if="refreshing"
			role="status"
			class="pointer-events-none absolute inset-0 flex items-center justify-center text-ink-gray-6"
		>
			<Spinner size="md" />
			<span class="sr-only">Updating</span>
		</span>
	</div>
</template>
