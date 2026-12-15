<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Combobox } from "frappe-ui";
import { useDebounced } from "../../../data/debounce";
import { useCandidatesCall, type JobOptions } from "../../../data/candidates";

const emit = defineEmits<{ loaded: [options: JobOptions] }>();

const props = withDefaults(defineProps<{ all?: boolean }>(), { all: true });

const job = defineModel<string>({ required: true });
const scope = defineModel<"" | "all">("scope", { default: "" });

// Combobox values cannot be empty, so "All open jobs" and "All jobs" use these.
const OPEN_JOBS = "__all__";
const ALL_JOBS = "__every__";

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

const showsScopes = computed(() => props.all && !search.value);

const items = computed(() => [
	...(!showsScopes.value
		? []
		: [
				{ label: "All open jobs", value: OPEN_JOBS },
				{ label: "All jobs", value: ALL_JOBS },
		  ]),
	...(options.data?.jobs ?? []).map((row) => ({ label: row.title, value: row.name })),
]);

const value = computed({
	get: () =>
		job.value || (!showsScopes.value ? null : scope.value === "all" ? ALL_JOBS : OPEN_JOBS),
	set: (next: string | number | null | undefined) => {
		const picked = next && next !== OPEN_JOBS && next !== ALL_JOBS ? String(next) : "";
		job.value = picked;
		scope.value = next === ALL_JOBS ? "all" : "";
	},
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
		:placeholder="props.all ? (scope === 'all' ? 'All jobs' : 'All open jobs') : 'Pick a job'"
		empty-text="No job matches"
		class="w-40"
		aria-label="Job"
		@update:open="query = ''"
	>
		<template #prefix>
			<span class="lucide-briefcase size-3.5 text-ink-gray-5" aria-hidden="true" />
		</template>
	</Combobox>
</template>
