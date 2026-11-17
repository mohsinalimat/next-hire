<script setup lang="ts">
/** One titled block of a settings panel. Blocks after the first get a divider above. */
defineProps<{ title: string; description?: string }>();
</script>

<template>
	<section
		class="flex flex-col gap-3.5 border-t border-outline-gray-1 py-5 first:border-t-0"
		:aria-label="title"
	>
		<div class="flex items-end justify-between gap-3">
			<div class="flex min-w-0 flex-col gap-0.5">
				<h3 class="text-base-medium text-ink-gray-9">{{ title }}</h3>
				<p v-if="description" class="text-sm text-ink-gray-5">{{ description }}</p>
			</div>
			<div v-if="$slots.actions" class="flex shrink-0 items-center gap-2">
				<slot name="actions" />
			</div>
		</div>
		<slot />
	</section>
</template>
