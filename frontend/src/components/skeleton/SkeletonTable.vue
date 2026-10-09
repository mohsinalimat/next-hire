<script setup lang="ts">
import { computed } from "vue";

const props = withDefaults(
	defineProps<{
		/** Relative column widths, as CSS grid `fr` values. */
		columns?: number[];
		rows?: number;
	}>(),
	{ columns: () => [4, 1, 1, 1, 1.5], rows: 4 }
);

const gridTemplate = computed(() =>
	props.columns.map((width) => `minmax(0, ${width}fr)`).join(" ")
);
</script>

<template>
	<div class="overflow-x-auto">
		<div class="min-w-[36rem]">
			<div
				class="grid h-8 items-center gap-4 px-2"
				:style="{ gridTemplateColumns: gridTemplate }"
			>
				<div
					v-for="(_, c) in columns"
					:key="c"
					class="h-2.5 w-12 rounded-1 bg-surface-gray-2"
				/>
			</div>
			<div
				v-for="r in rows"
				:key="r"
				class="grid h-12 items-center gap-4 border-t border-outline-gray-1 px-2"
				:style="{ gridTemplateColumns: gridTemplate }"
			>
				<div
					v-for="(_, c) in columns"
					:key="c"
					class="h-3.5 rounded-1 bg-surface-gray-2"
					:class="c === 0 ? 'w-3/4' : 'w-2/3'"
				/>
			</div>
		</div>
	</div>
</template>
