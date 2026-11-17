<script setup lang="ts">
import { ScrollArea } from "frappe-ui";

/**
 * One settings panel: a fixed header and a scrolling body. A SettingsFooter can follow it.
 * Replaces frappe-ui SettingsHeader and SettingsBody, whose 4.4rem side padding is
 * wider than the design's 24px (16px on phones).
 */
defineProps<{ title: string; description?: string }>();
</script>

<template>
	<div
		class="flex shrink-0 flex-col gap-0.5 border-b border-outline-gray-1 px-4 pb-3.5 pt-5 sm:px-6"
	>
		<h2 class="text-lg font-semibold text-ink-gray-8">{{ title }}</h2>
		<p v-if="description" class="text-base text-ink-gray-6">{{ description }}</p>
	</div>
	<ScrollArea class="min-h-0 flex-1" viewport-class="px-4 pb-6 sm:px-6">
		<slot />
	</ScrollArea>
</template>
