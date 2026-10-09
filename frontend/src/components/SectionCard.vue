<script setup lang="ts">
import { Tooltip } from "frappe-ui";

defineProps<{
	title: string;
	/** Short help text, shown in a tooltip next to the title. */
	info?: string;
}>();

defineSlots<{
	badge?: () => unknown;
	actions?: () => unknown;
	default: () => unknown;
}>();
</script>

<template>
	<section
		class="flex min-w-0 flex-col gap-3 rounded-6 border border-outline-gray-2 bg-surface-base p-3"
	>
		<header class="flex min-h-7 flex-wrap items-center justify-between gap-2">
			<h2 class="flex items-center gap-2 text-md font-medium text-ink-gray-9">
				{{ title }}
				<Tooltip v-if="info" :text="info">
					<span class="lucide-info size-3.5 text-ink-gray-5" :aria-label="info" />
				</Tooltip>
				<slot name="badge" />
			</h2>
			<div v-if="$slots.actions" class="flex items-center gap-2">
				<slot name="actions" />
			</div>
		</header>
		<div class="flex min-h-0 flex-1 flex-col">
			<slot />
		</div>
	</section>
</template>
