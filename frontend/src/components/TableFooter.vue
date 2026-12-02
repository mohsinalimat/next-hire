<script setup lang="ts">
import { computed } from "vue";
import { Button, Spinner, TabButtons, Tooltip } from "frappe-ui";
import { ListFooter } from "frappe-ui/experimental";
import { PAGE_LENGTHS } from "../data/paged";

const props = defineProps<{
	rowCount: number;
	/** More rows follow on the server. Without it, the rows shown are all the rows. */
	hasMore: boolean;
	/** The matching rows, from the list's count call (`useListCount`). Null until it answers. */
	count: number | null;
	/** `count` is a lower bound: the server stopped counting there. Shows "1000+". */
	countMore?: boolean;
	/** The count is loading. */
	countLoading?: boolean;
	/** The next rows are loading. "Load More" spins. */
	loading?: boolean;
	/** Anything in the table is loading. The footer controls are disabled until it is done. */
	busy?: boolean;
}>();
defineEmits<{ loadMore: []; countAll: [] }>();

const pageLength = defineModel<number>({ required: true });

const total = computed(() => {
	if (!props.hasMore) return String(props.rowCount);
	if (props.count === null) return props.countMore ? `${props.rowCount}+` : null;
	return props.countMore ? `${Math.max(props.count, props.rowCount)}+` : String(props.count);
});
</script>

<template>
	<ListFooter
		v-model="pageLength"
		class="shrink-0 flex-wrap border-t border-outline-gray-1 px-5 py-2"
		:options="{ rowCount }"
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
				class="max-sm:hidden"
			/>
		</template>
		<template #right>
			<div class="ms-auto flex items-center">
				<template v-if="hasMore">
					<Button
						label="Load More"
						:loading="loading"
						:disabled="busy"
						@click="$emit('loadMore')"
					/>
					<div class="mx-3 h-4 border-l border-outline-gray-2" />
				</template>
				<span class="flex items-center gap-1 text-base tabular-nums text-ink-gray-5">
					{{ rowCount }} of
					<template v-if="hasMore && countMore">
						<Tooltip
							:text="
								countLoading
									? 'Counting every row…'
									: 'Click to load the exact count'
							"
						>
							<button
								type="button"
								class="tabular-nums decoration-dotted underline-offset-2 hover:text-ink-gray-8 hover:underline focus-visible:underline focus-visible:outline-none disabled:cursor-default disabled:text-ink-gray-4 disabled:no-underline"
								:disabled="countLoading"
								:aria-label="`${total}, load the exact count`"
								@click="$emit('countAll')"
							>
								{{ total }}
							</button>
						</Tooltip>
						<Spinner v-if="countLoading" class="size-3.5" aria-label="Counting" />
					</template>
					<Spinner
						v-else-if="total === null && countLoading"
						class="size-3.5"
						aria-label="Counting"
					/>
					<template v-else>{{ total ?? "?" }}</template>
				</span>
			</div>
		</template>
	</ListFooter>
</template>
