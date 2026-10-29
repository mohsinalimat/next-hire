<script setup lang="ts">
import { Tooltip } from "frappe-ui";

defineProps<{ text: string }>();
</script>

<template>
	<Tooltip :text="text">
		<span
			class="lucide-circle-help inline-block size-3.5 shrink-0 cursor-help align-middle text-ink-gray-4 hover:text-ink-gray-7 focus-visible:text-ink-gray-7 focus-visible:outline-none"
			role="img"
			tabindex="0"
			:aria-label="text"
		/>
	</Tooltip>
</template>
