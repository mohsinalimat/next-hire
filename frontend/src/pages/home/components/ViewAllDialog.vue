<script setup lang="ts" generic="Row">
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { Button, Dialog, Spinner } from "frappe-ui";
import DialogBody from "../../../components/DialogBody.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonList from "../../../components/skeleton/SkeletonList.vue";
import { usePagedCall } from "../../../data/paged";

// "View all" of a Home widget: every row of its list, a page at a time. The next page
// loads when the end of the list scrolls into view, or with Load more. Mount it on the
// first open: the call goes out only then.
const props = withDefaults(
	defineProps<{
		title: string;
		/** A line under the title, such as the widget's tab. The count follows it. */
		description?: string;
		/** The widget's endpoint, with `limit` and `offset`, which sends `total`. */
		method: string;
		params?: Record<string, unknown>;
		/** What tells two rows apart: their `name`, unless several rows share one. */
		rowKey?: (row: Row) => string;
		emptyTitle: string;
		emptyDescription?: string;
	}>(),
	{
		description: undefined,
		params: () => ({}),
		rowKey: (row: Row) => String((row as { name?: unknown }).name ?? ""),
		emptyDescription: undefined,
	}
);
const open = defineModel<boolean>("open", { required: true });

defineSlots<{ row: (props: { row: Row }) => unknown }>();

const PAGE = 20;
const list = usePagedCall<{ rows: Row[]; total?: number | null; has_more?: boolean }>(
	props.method,
	() => props.params,
	ref(PAGE),
	(row) => props.rowKey(row as Row)
);
const rows = computed(() => list.data?.rows ?? []);
const subtitle = computed(() => {
	const total = list.data?.total;
	return [props.description, total != null ? `${total} in all` : null]
		.filter(Boolean)
		.join(" · ");
});

// The end of the list: the next page loads once it is in view. After a failed page it
// waits for Load more, so a list that still ends in view does not ask again and again.
const end = ref<HTMLElement | null>(null);
const failed = ref(false);
async function loadMore() {
	failed.value = !(await list.loadMore());
}
const observer = new IntersectionObserver((entries) => {
	if (!failed.value && entries.some((entry) => entry.isIntersecting)) loadMore();
});
watch(end, (element, old) => {
	if (old) observer.unobserve(old);
	if (element) observer.observe(element);
});
onBeforeUnmount(() => observer.disconnect());
</script>

<template>
	<Dialog v-model:open="open" :title="title" size="2xl">
		<Dialog.Description class="-mt-2 mb-3 min-h-5 text-p-base text-ink-gray-6">
			{{ subtitle }}
		</Dialog.Description>
		<DialogBody>
			<DataState
				:loading="list.pending"
				:refreshing="list.refreshing"
				:error="list.error?.message"
				:empty="!rows.length"
				:title="emptyTitle"
				:description="emptyDescription"
			>
				<template #skeleton><SkeletonList :rows="6" lead="avatar" /></template>
				<div class="flex flex-col">
					<template v-for="row in rows" :key="rowKey(row)">
						<slot name="row" :row="row" />
					</template>
					<div v-if="list.hasMore" class="flex justify-center py-2">
						<Spinner
							v-if="list.loadingMore"
							class="size-4 text-ink-gray-5"
							aria-label="Loading more"
						/>
						<!-- Made again after each page, so a list that still ends in view loads on. -->
						<div v-else ref="end">
							<Button variant="ghost" label="Load more" @click="loadMore()" />
						</div>
					</div>
				</div>
			</DataState>
		</DialogBody>
	</Dialog>
</template>
