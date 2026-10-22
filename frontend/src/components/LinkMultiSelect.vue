<script setup lang="ts">
import { computed, ref } from "vue";
import { MultiSelect } from "frappe-ui";
import { useCachedCall } from "../data/call";
import { useDebounced } from "../data/debounce";

const props = withDefaults(
	defineProps<{ doctype: string; placeholder?: string; limit?: number }>(),
	{ placeholder: "Pick values", limit: 5 }
);
const value = defineModel<string[]>({ required: true });

type LinkResult = { value: string; label?: string; description?: string };

const query = ref("");
const search = useDebounced(() => query.value);

const opened = ref(false);
const links = useCachedCall<LinkResult[]>(
	"frappe.desk.search.search_link",
	() => ({ doctype: props.doctype, txt: search.value, page_length: props.limit }),
	() => opened.value
);

// Every label seen, by value, so a picked record keeps its label after the search changes.
const labels = new Map<string, string>();
const options = computed(() => {
	const rows = (links.data ?? []).map((row) => {
		const label = row.label && row.label !== row.value ? row.label : row.value;
		labels.set(row.value, label);
		return {
			label,
			value: row.value,
			description: label !== row.value ? row.value : undefined,
		};
	});
	const missing = value.value
		.filter((name) => !rows.some((row) => row.value === name))
		.map((name) => ({ label: labels.get(name) ?? name, value: name }));
	return [...missing, ...rows];
});

const model = computed({
	get: () => value.value,
	set: (next: Array<string | number>) => (value.value = next.map(String)),
});
</script>

<template>
	<MultiSelect
		v-model="model"
		v-model:query="query"
		:options="options"
		:filterable="false"
		:loading="links.pending || (links.fetching && Boolean(search))"
		:placeholder="placeholder"
		:empty-text="`No ${doctype} matches`"
		class="w-full min-w-0"
		@update:open="(open: boolean) => open && (opened = true)"
	/>
</template>
