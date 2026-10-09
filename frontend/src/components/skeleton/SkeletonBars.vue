<script setup lang="ts">
withDefaults(
	defineProps<{
		rows?: number;
		/** "funnel": each bar shorter than the one before. "share": mixed widths. */
		shape?: "funnel" | "share";
	}>(),
	{ rows: 6, shape: "share" }
);

const shareWidths = [80, 55, 40, 30, 20, 12, 8];

function width(index: number, rows: number, shape: "funnel" | "share") {
	if (shape === "funnel") return 100 - (index * 70) / Math.max(rows - 1, 1);
	return shareWidths[index % shareWidths.length];
}
</script>

<template>
	<!-- Horizontal bars with a label and a value, for a funnel or a share-by-source list. -->
	<div class="flex flex-col gap-2.5">
		<div
			v-for="(_, i) in rows"
			:key="i"
			class="grid grid-cols-[6rem_minmax(0,1fr)_2.5rem] items-center gap-3"
		>
			<div class="h-3 w-20 rounded-1 bg-surface-gray-2" />
			<div
				class="h-5 rounded-2 bg-surface-gray-2"
				:style="{ width: `${width(i, rows, shape)}%` }"
			/>
			<div class="h-3 w-8 justify-self-end rounded-1 bg-surface-gray-2" />
		</div>
	</div>
</template>
