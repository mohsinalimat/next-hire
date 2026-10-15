<script setup lang="ts">
withDefaults(
	defineProps<{
		rows?: number;
		/** Leading shape: a round avatar, a small square icon, or nothing. */
		lead?: "avatar" | "icon" | "none";
		/** Draw a short block at the end of each row, such as a date or button. */
		trailing?: boolean;
	}>(),
	{ rows: 5, lead: "icon", trailing: true }
);
</script>

<template>
	<div class="flex flex-col">
		<div v-for="i in rows" :key="i" class="flex items-center gap-3 px-1 py-2.5">
			<div v-if="lead === 'avatar'" class="size-8 shrink-0 rounded-full bg-surface-gray-2" />
			<div v-else-if="lead === 'icon'" class="size-4 shrink-0 rounded-1 bg-surface-gray-2" />
			<div class="flex min-w-0 grow flex-col gap-1.5">
				<div
					class="h-3.5 rounded-1 bg-surface-gray-2"
					:class="i % 2 ? 'w-2/3' : 'w-1/2'"
				/>
				<div class="h-3 w-1/3 rounded-1 bg-surface-gray-2" />
			</div>
			<div v-if="trailing" class="h-6 w-16 shrink-0 rounded-4 bg-surface-gray-2" />
		</div>
	</div>
</template>
