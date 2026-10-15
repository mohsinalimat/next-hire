<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";
import { Button, debounce, Dropdown, TextInput } from "frappe-ui";
import { DESK_ROUTE } from "../../../constants";

const SEARCH_DELAY_MS = 300;

const props = defineProps<{
	departments: string[];
	/** Desk list the "…" menu opens, for example "job-opening". */
	deskList: string;
}>();

defineSlots<{
	/** Extra buttons before the "…" menu, for example Columns. */
	default?: () => unknown;
}>();

const search = defineModel<string>("search", { required: true });
const department = defineModel<string>("department", { required: true });

const searching = ref(Boolean(search.value));
const typed = ref(search.value);
const input = ref<{ focus: () => void } | null>(null);
const commit = debounce((value: string) => (search.value = value), SEARCH_DELAY_MS);
watch(typed, (value) => commit(value));

async function openSearch() {
	searching.value = true;
	await nextTick();
	input.value?.focus();
}

function closeSearch() {
	if (!typed.value) searching.value = false;
}

const filterOptions = computed(() => [
	{
		label: "All departments",
		selected: !department.value,
		onClick: () => (department.value = ""),
	},
	...props.departments.map((name) => ({
		label: name,
		selected: department.value === name,
		onClick: () => (department.value = name),
	})),
]);

const moreOptions = computed(() => [
	{
		label: "Open in Desk",
		onClick: () => window.open(`${DESK_ROUTE}/${props.deskList}`, "_blank"),
	},
]);
</script>

<template>
	<span class="flex items-center gap-1">
		<TextInput
			v-if="searching"
			ref="input"
			v-model="typed"
			placeholder="Search jobs"
			class="w-44"
			aria-label="Search jobs"
			@blur="closeSearch"
			@keydown.esc="(typed = ''), (searching = false)"
		>
			<template #prefix><span class="lucide-search size-3.5 text-ink-gray-5" /></template>
		</TextInput>
		<Button v-else variant="ghost" label="Search" @click="openSearch">
			<template #prefix><span class="lucide-search size-3.5" aria-hidden="true" /></template>
		</Button>
		<Dropdown :options="filterOptions" align="end">
			<Button variant="ghost" :label="department ? `Filter: ${department}` : 'Filter'" />
		</Dropdown>
		<slot />
		<Dropdown :options="moreOptions" align="end">
			<Button variant="ghost" aria-label="More options">
				<span class="lucide-ellipsis size-4" aria-hidden="true" />
			</Button>
		</Dropdown>
	</span>
</template>
