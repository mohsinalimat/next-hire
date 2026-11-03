<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Combobox } from "frappe-ui";
import { useDebounced } from "../../../data/debounce";
import { useCandidatesCall, type JobOptions } from "../../../data/candidates";

const emit = defineEmits<{ loaded: [options: JobOptions] }>();

const props = withDefaults(defineProps<{ all?: boolean }>(), { all: true });

const job = defineModel<string>({ required: true });

// Combobox values cannot be empty, so "All open jobs" uses this one.
const ALL_JOBS = "__all__";

const query = ref("");
const search = useDebounced(() => query.value);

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

const items = computed(() => [
	...(search.value || !props.all ? [] : [{ label: "All open jobs", value: ALL_JOBS }]),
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
		:placeholder="props.all ? 'All open jobs' : 'Pick a job'"
		empty-text="No open job matches"
		class="w-40"
		aria-label="Job"
		@update:open="(open: boolean) => open && (query = '')"
	>
		<template #prefix>
			<span class="lucide-briefcase size-3.5 text-ink-gray-5" aria-hidden="true" />
		</template>
	</Combobox>
</template>
