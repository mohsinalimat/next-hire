<script setup lang="ts">
withDefaults(
	defineProps<{
		/** Number of x-axis groups, such as months. */
		groups?: number;
		/** Bars per group: 1 for one series, 2 for plan vs actual. */
		series?: 1 | 2;
		/** Chart height as a Tailwind class. */
		heightClass?: string;
	}>(),
	{ groups: 6, series: 1, heightClass: "h-48" }
);

// Fixed heights, so the placeholder looks like a chart and does not jump between renders.
const heights = [
	[35, 60],
	[50, 70],
	[30, 85],
	[45, 55],
	[25, 40],
	[40, 65],
	[55, 75],
	[20, 50],
	[45, 60],
	[30, 70],
	[50, 80],
	[35, 45],
];
</script>

<template>
	<div class="flex flex-col gap-2">
		<div class="relative flex items-end justify-around px-4" :class="heightClass">
			<div class="absolute inset-0 flex flex-col justify-between">
				<div
					v-for="i in 5"
					:key="i"
					class="w-full border-t border-dashed border-outline-gray-2"
				/>
			</div>
			<div v-for="g in groups" :key="g" class="relative z-10 flex h-full items-end gap-1.5">
				<div
					v-for="s in series"
					:key="s"
					class="w-3 rounded-t-1 bg-surface-gray-2"
					:style="{
						height: `${heights[(g - 1) % heights.length][series === 1 ? 1 : s - 1]}%`,
					}"
				/>
			</div>
		</div>
		<div class="flex justify-around px-4">
			<div v-for="g in groups" :key="g" class="h-2 w-6 rounded-1 bg-surface-gray-2" />
		</div>
	</div>
</template>
