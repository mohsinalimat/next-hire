<script setup lang="ts">
import { Icon } from "frappe-ui";

defineProps<{
	icon: string;
	title: string;
	description: string;
}>();
</script>

<template>
	<div
		class="mx-auto flex min-h-[calc(100vh-4rem)] max-w-[770px] items-center justify-center px-3 sm:px-5"
	>
		<div
			class="flex flex-col items-center justify-center gap-3 rounded-6 px-6 py-16 text-center"
		>
			<Icon :icon="icon" class="size-8 text-ink-gray-4" />
			<h2 class="text-lg font-semibold text-ink-gray-7">{{ title }}</h2>
			<p class="max-w-sm text-sm text-ink-gray-5">{{ description }}</p>
			<slot />
		</div>
	</div>
</template>
