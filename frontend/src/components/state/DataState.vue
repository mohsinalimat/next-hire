<script setup lang="ts">
import EmptyState from "./EmptyState.vue";

defineProps<{
	/** Data is loading. Shows the skeleton, pulsing. */
	loading?: boolean;
	/** Loaded, but there is nothing to show. Shows the skeleton faded, with the message on top. */
	empty?: boolean;
	/** Message title when empty. */
	title: string;
	/** Message detail when empty. */
	description?: string;
}>();

defineSlots<{
	/** Placeholder shaped like the real content: list, table, chart or stats. */
	skeleton: () => unknown;
	/** The real content. */
	default: () => unknown;
}>();
</script>

<template>
	<div v-if="loading || empty" class="relative min-h-0 flex-1">
		<div
			aria-hidden="true"
			class="pointer-events-none select-none"
			:class="loading ? 'motion-safe:animate-pulse' : 'opacity-70'"
		>
			<slot name="skeleton" />
		</div>
		<span v-if="loading" role="status" class="sr-only">Loading</span>
		<EmptyState v-else :title="title" :description="description" />
	</div>
	<slot v-else />
</template>
