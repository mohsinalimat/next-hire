<script setup lang="ts">
withDefaults(
	defineProps<{
		count?: number;
		/** Draw each stat in its own bordered tile. */
		tiles?: boolean;
	}>(),
	{ count: 4, tiles: false }
);
</script>

<template>
	<!-- Label, big number and a note, repeated. For KPI tiles and balance cards. -->
	<div class="grid grid-cols-[repeat(auto-fit,minmax(10rem,1fr))] gap-4">
		<div
			v-for="i in count"
			:key="i"
			class="flex flex-col gap-2"
			:class="tiles ? 'rounded-6 border border-outline-gray-2 p-3' : ''"
		>
			<div class="h-3 w-24 rounded-1 bg-surface-gray-2" />
			<div class="h-6 w-14 rounded-1 bg-surface-gray-2" />
			<div class="h-3 w-28 rounded-1 bg-surface-gray-2" />
		</div>
	</div>
</template>
