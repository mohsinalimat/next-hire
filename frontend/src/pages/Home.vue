<script setup lang="ts">
import { Button, Icon, PageHeader, PageHeaderTitle, useColorScheme } from "frappe-ui";

const { resolvedColorScheme, toggleColorScheme } = useColorScheme();
</script>

<template>
	<PageHeader>
		<PageHeaderTitle title="Next Hire" />
		<div class="flex items-center gap-2">
			<Button
				:icon="resolvedColorScheme === 'dark' ? 'lucide-sun' : 'lucide-moon'"
				:tooltip="resolvedColorScheme === 'dark' ? 'Light mode' : 'Dark mode'"
				aria-label="Switch light and dark mode"
				@click="toggleColorScheme"
			/>
			<Button icon-left="lucide-layout-grid" label="Open Desk" href="/app" />
		</div>
	</PageHeader>

	<div
		class="mx-auto flex min-h-[calc(100vh-4rem)] max-w-[770px] items-center justify-center px-3 sm:px-5"
	>
		<div
			class="flex flex-col items-center justify-center gap-3 rounded-lg px-6 py-16 text-center"
		>
			<Icon icon="lucide-construction" class="size-8 text-ink-gray-4" />
			<h2 class="text-lg font-semibold text-ink-gray-7">Work in Progress</h2>
			<p class="max-w-sm text-sm text-ink-gray-4">
				This page is under construction. Check back soon for updates.
			</p>
		</div>
	</div>
</template>
