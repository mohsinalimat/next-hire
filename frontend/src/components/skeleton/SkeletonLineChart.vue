<script setup lang="ts">
withDefaults(
	defineProps<{
		/** Number of lines, such as one per job. */
		lines?: number;
		heightClass?: string;
	}>(),
	{ lines: 3, heightClass: "h-48" }
);

// Fixed paths in a 0..100 box, so the placeholder looks like a chart.
const paths = [
	"M0 80 L15 72 L30 74 L45 60 L60 62 L75 48 L90 42 L100 40",
	"M0 60 L15 58 L30 50 L45 52 L60 40 L75 38 L90 30 L100 32",
	"M0 40 L15 36 L30 34 L45 30 L60 24 L75 22 L90 18 L100 16",
	"M0 25 L15 22 L30 20 L45 18 L60 14 L75 12 L90 10 L100 8",
];
</script>

<template>
	<div class="flex flex-col gap-2">
		<div class="relative" :class="heightClass">
			<div class="absolute inset-0 flex flex-col justify-between">
				<div
					v-for="i in 5"
					:key="i"
					class="w-full border-t border-dashed border-outline-gray-2"
				/>
			</div>
			<svg
				class="absolute inset-0 size-full text-ink-gray-3"
				viewBox="0 0 100 100"
				preserveAspectRatio="none"
			>
				<path
					v-for="(d, i) in paths.slice(0, lines)"
					:key="i"
					:d="d"
					fill="none"
					stroke="currentColor"
					stroke-width="2"
					vector-effect="non-scaling-stroke"
				/>
			</svg>
		</div>
		<div class="flex justify-between">
			<div v-for="i in 7" :key="i" class="h-2 w-6 rounded-1 bg-surface-gray-2" />
		</div>
	</div>
</template>
