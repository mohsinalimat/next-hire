<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { debounce, MultiSelect, useCall } from "frappe-ui";
import { API, queryParams } from "../../data/call";
import { showError } from "../../data/notify";
import { GET_STAGES, STAGE_PAGE, type Stage } from "../../data/settings";

/**
 * Picks the stages of one funnel step. It loads the first STAGE_PAGE stages when it
 * opens and searches the rest on the server. Stages that another step has show
 * disabled, with that step's name, so a search for them explains why.
 */
const props = defineProps<{
	/** Stage name to the name of the other step that has it. */
	taken: Record<string, string>;
	disabled?: boolean;
	placeholder?: string;
}>();
const value = defineModel<string[]>({ required: true });

const SEARCH_DELAY_MS = 250;

const open = ref(false);
const query = ref("");
const rows = ref<Stage[]>([]);
const loading = ref(false);
let latest = 0;
const stages = useCall<{ rows: Stage[] }, Record<string, unknown>>({
	url: API + GET_STAGES,
	immediate: false,
});

async function load(search: string) {
	const run = ++latest;
	loading.value = true;
	try {
		const page = (await stages.submit(queryParams({ search, limit: STAGE_PAGE }))) as {
			rows: Stage[];
		};
		if (run === latest) rows.value = page.rows;
	} catch (error) {
		if (run === latest) showError(error, "Could not load the stages");
	} finally {
		if (run === latest) loading.value = false;
	}
}

const loadLater = debounce((text: string) => load(text.trim()), SEARCH_DELAY_MS);
watch(query, (text) => open.value && loadLater(text));
watch(open, (isOpen) => isOpen && load(""));

const options = computed(() => {
	// The chosen stages always show, so they keep their labels when a search hides them.
	const names = [...value.value, ...rows.value.map((row) => row.name)];
	return [...new Set(names)].map((name) => ({
		label: name,
		value: name,
		disabled: name in props.taken,
		description: name in props.taken ? `In ${props.taken[name]}` : undefined,
	}));
});
</script>

<template>
	<MultiSelect
		v-model="value"
		v-model:open="open"
		v-model:query="query"
		:options="options"
		:filterable="false"
		:loading="loading"
		:disabled="disabled"
		:placeholder="placeholder"
		empty-text="No stage matches"
		class="w-full min-w-0"
	/>
</template>
