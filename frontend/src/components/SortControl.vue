<script setup lang="ts" generic="T extends string">
import { computed } from "vue";
import { Button, Dropdown } from "frappe-ui";
import type { SortOption, SortOrder } from "../data/sort";

/** Sort like a Desk list: a button that flips the direction, and a menu of fields. */
const props = defineProps<{ options: readonly SortOption<T>[] }>();
const sort = defineModel<T>("sort", { required: true });
const order = defineModel<SortOrder>("order", { required: true });

const label = computed(
	() => props.options.find((option) => option.value === sort.value)?.label ?? "Sort"
);
const menu = computed(() =>
	props.options.map((option) => ({
		label: option.label,
		icon: option.value === sort.value ? "lucide-check" : undefined,
		onClick: () => (sort.value = option.value),
	}))
);
</script>

<template>
	<span class="flex shrink-0 items-center">
		<Button
			class="rounded-r-none"
			:icon="
				order === 'asc' ? 'lucide-arrow-up-narrow-wide' : 'lucide-arrow-down-wide-narrow'
			"
			:aria-label="
				order === 'asc'
					? 'Ascending, switch to descending'
					: 'Descending, switch to ascending'
			"
			:title="order === 'asc' ? 'Ascending' : 'Descending'"
			@click="order = order === 'asc' ? 'desc' : 'asc'"
		/>
		<Dropdown :options="menu" align="end">
			<Button
				class="rounded-l-none border-l border-outline-gray-2"
				:label="label"
				icon-right="lucide-chevron-down"
				aria-label="Sort by"
			/>
		</Dropdown>
	</span>
</template>
