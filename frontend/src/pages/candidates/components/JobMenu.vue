<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Combobox, debounce } from "frappe-ui";
import { useCandidatesCall, type JobOptions } from "../utils/api";

const emit = defineEmits<{ loaded: [options: JobOptions] }>();

const job = defineModel<string>({ required: true });

const SEARCH_DELAY_MS = 250;
// Combobox values cannot be empty, so "All open jobs" uses this one.
const ALL_JOBS = "__all__";

const query = ref("");
const search = ref("");
const commit = debounce((value: string) => (search.value = value.trim()), SEARCH_DELAY_MS);
watch(query, (value) => commit(value));

const options = useCandidatesCall<JobOptions>("get_job_options", () => ({
	search: search.value || undefined,
	selected: job.value || undefined,
}));

watch(
	() => options.data,
	(data) => {
		if (data && !search.value) emit("loaded", data);
	},
	{ immediate: true }
);

const counts = computed(() => {
	const map: Record<string, number | null> = {};
	for (const row of options.data?.jobs ?? []) map[row.name] = row.count;
	return map;
});

const items = computed(() => [
	...(search.value ? [] : [{ label: "All open jobs", value: ALL_JOBS }]),
	...(options.data?.jobs ?? []).map((row) => ({ label: row.title, value: row.name })),
]);

const value = computed({
	get: () => job.value || ALL_JOBS,
	set: (next: string | number | null | undefined) =>
		(job.value = !next || next === ALL_JOBS ? "" : String(next)),
});
</script>

<template>
	<Combobox
		v-model="value"
		v-model:query="query"
		:options="items"
		:filterable="false"
		:loading="options.pending || (options.fetching && Boolean(search))"
		trigger="button"
		placeholder="All open jobs"
		empty-text="No open job matches"
		class="w-44"
		aria-label="Job"
		@update:open="(open: boolean) => open && (query = '')"
	>
		<template #prefix>
			<span class="lucide-briefcase size-3.5 text-ink-gray-5" aria-hidden="true" />
		</template>
		<template #item-suffix="{ item }">
			<span
				v-if="'value' in item && counts[item.value] != null"
				class="text-xs tabular-nums text-ink-gray-5"
			>
				{{ counts[item.value] }}
			</span>
		</template>
	</Combobox>
</template>
