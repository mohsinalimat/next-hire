<script setup lang="ts">
import { ref, watch } from "vue";
import { Button, Dialog } from "frappe-ui";
import { isPhone } from "../data/screen";

defineProps<{
	/** A filter is set, so More options shows a dot. */
	active?: boolean;
}>();

defineSlots<{
	/** Before the search: the Refresh button. Shown on a phone too. */
	start?: () => unknown;
	/** Always shown: the search box. */
	default?: () => unknown;
	/** In the More options dialog on a phone: filters, sort, columns, view. */
	more?: () => unknown;
}>();

const open = ref(false);
watch(isPhone, () => (open.value = false));
</script>

<template>
	<template v-if="!isPhone">
		<slot name="start" />
		<slot />
		<slot name="more" />
	</template>
	<div v-else class="flex w-full items-center gap-2">
		<slot name="start" />
		<div class="flex min-w-0 flex-1 items-center gap-2 [&>*]:min-w-0 [&>*]:flex-1">
			<slot />
		</div>
		<span class="relative shrink-0">
			<Button
				icon="lucide-sliders-horizontal"
				aria-label="More options"
				aria-haspopup="dialog"
				@click="open = true"
			/>
			<span
				v-if="active"
				class="pointer-events-none absolute end-1 top-1 size-1.5 rounded-full bg-surface-blue-7"
				aria-label="Filters set"
			/>
		</span>
		<Dialog v-model:open="open" title="More options">
			<div class="flex flex-wrap items-center gap-2">
				<slot name="more" />
			</div>
			<template #actions>
				<div class="flex justify-end">
					<Button variant="solid" label="Done" @click="open = false" />
				</div>
			</template>
		</Dialog>
	</div>
</template>
