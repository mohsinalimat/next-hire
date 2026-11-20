<script setup lang="ts">
defineProps<{
	title: string;
	description?: string;
}>();
</script>

<template>
	<!-- Sits over a faded skeleton. The radial fade keeps the text readable on top of it. -->
	<div class="pointer-events-none absolute inset-0 z-10 flex items-center justify-center p-4">
		<div
			class="absolute inset-0"
			:style="{
				backgroundImage:
					'radial-gradient(ellipse at center, var(--nh-card-bg,var(--surface-base)) 10%, color-mix(in srgb, var(--nh-card-bg,var(--surface-base)) 90%, transparent) 25%, transparent 70%)',
			}"
		/>
		<div class="relative flex max-w-64 flex-col items-center gap-1 text-center">
			<span class="text-base font-medium text-ink-gray-8">{{ title }}</span>
			<span v-if="description" class="text-sm text-ink-gray-6">{{ description }}</span>
		</div>
	</div>
</template>
