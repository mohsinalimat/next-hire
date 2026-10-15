<script setup lang="ts">
import { Button, TabButtons } from "frappe-ui";
import { ListFooter } from "frappe-ui/experimental";

defineProps<{
	rowCount: number;
	totalCount: number;
	/** The next rows are loading. "Load More" spins. */
	loading?: boolean;
	/** Anything in the table is loading. The footer controls are disabled until it is done. */
	busy?: boolean;
}>();
defineEmits<{ loadMore: [] }>();

const PAGE_LENGTHS = [20, 50, 100];

const pageLength = defineModel<number>({ required: true });
</script>

<template>
	<ListFooter
		v-model="pageLength"
		class="shrink-0 border-t border-outline-gray-1 px-5 py-2"
		:options="{ rowCount, totalCount }"
	>
		<template #left>
			<TabButtons
				v-model="pageLength"
				:options="
					PAGE_LENGTHS.map((length) => ({
						label: String(length),
						value: length,
						disabled: busy,
					}))
				"
				aria-label="Rows per load"
			/>
		</template>
		<template #right>
			<div class="flex items-center">
				<template v-if="rowCount < totalCount">
					<Button
						label="Load More"
						:loading="loading"
						:disabled="busy"
						@click="$emit('loadMore')"
					/>
					<div class="mx-3 h-4 border-l border-outline-gray-2" />
				</template>
				<span class="text-base tabular-nums text-ink-gray-5">
					{{ rowCount }} of {{ totalCount }}
				</span>
			</div>
		</template>
	</ListFooter>
</template>
