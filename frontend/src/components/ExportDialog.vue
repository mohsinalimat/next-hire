<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Button, Checkbox, Dialog, TabButtons } from "frappe-ui";
import DataState from "./state/DataState.vue";
import DebouncedInput from "./DebouncedInput.vue";
import SkeletonList from "./skeleton/SkeletonList.vue";
import { useCachedCall } from "../data/call";
import { showError } from "../data/notify";
import {
	GET_EXPORT_FIELDS,
	exportList,
	type ExportFields,
	type ExportFormat,
	type ExportList,
} from "../data/csv";

const props = defineProps<{
	list: ExportList;
	/** The list's filters and sort, as the list sends them. */
	params: Record<string, unknown>;
	/** The page's shown columns, in order: their fields are ticked at first. */
	columns: string[];
}>();

const open = defineModel<boolean>("open", { default: false });
/** True while an export runs, also a background one after the dialog closed. */
const busy = defineModel<boolean>("busy", { default: false });

// The Download request, until its file downloads or it goes to the background. A
// background export does not block the next one: `running` counts them for `busy`.
const requesting = ref(false);
const running = ref(0);
watch(running, (count) => (busy.value = count > 0));

const FORMATS = [
	{ label: "Excel", value: "xlsx" },
	{ label: "CSV", value: "csv" },
];
const FORMAT_KEY = "nh-export-format";

function readFormat(): ExportFormat {
	try {
		return localStorage.getItem(FORMAT_KEY) === "csv" ? "csv" : "xlsx";
	} catch {
		return "xlsx";
	}
}

const format = ref<ExportFormat>(readFormat());
watch(format, (value) => {
	try {
		localStorage.setItem(FORMAT_KEY, value);
	} catch {
		// The choice lasts until the page reloads.
	}
});

const fields = useCachedCall<ExportFields>(
	GET_EXPORT_FIELDS,
	() => ({ list_name: props.list }),
	() => open.value
);

// The fields of the shown columns, in the page's order, then the page's other fields,
// then the record's own (Job Applicant or Job Opening, `column` "record").
const RECORD = "record";
const all = computed(() => fields.data?.fields ?? []);
const shownFields = computed(() =>
	props.columns.flatMap((column) => all.value.filter((field) => field.column === column))
);
const otherFields = computed(() =>
	all.value.filter((field) => field.column !== RECORD && !props.columns.includes(field.column))
);
const recordFields = computed(() => all.value.filter((field) => field.column === RECORD));
const ordered = computed(() => [
	...shownFields.value,
	...otherFields.value,
	...recordFields.value,
]);

const picked = ref(new Set<string>());
function reset() {
	picked.value = new Set(shownFields.value.map((field) => field.key));
}
// Each time the dialog opens: the shown columns' fields, once the fields are in. A quiet
// reload of the fields while it is open (`refreshAll`) keeps what the user picked.
const resetPending = ref(false);
watch(
	open,
	(isOpen) => {
		if (isOpen) resetPending.value = true;
	},
	{ immediate: true }
);
watch(
	() => [resetPending.value, fields.data] as const,
	([pending, data]) => {
		if (!pending || !data) return;
		reset();
		resetPending.value = false;
	},
	{ immediate: true }
);

function toggle(key: string, on: boolean) {
	const next = new Set(picked.value);
	if (on) next.add(key);
	else next.delete(key);
	picked.value = next;
}
const allPicked = computed(
	() => ordered.value.length > 0 && picked.value.size === ordered.value.length
);
function pickAll() {
	picked.value = allPicked.value ? new Set() : new Set(ordered.value.map((field) => field.key));
}

const search = ref("");
watch(open, (isOpen) => isOpen && (search.value = ""));
const groups = computed(() => {
	const query = search.value.trim().toLowerCase();
	const matches = (items: typeof all.value) =>
		query ? items.filter((field) => field.label.toLowerCase().includes(query)) : items;
	return [
		{ label: "Shown on the page", items: matches(shownFields.value) },
		{ label: "Other columns of the page", items: matches(otherFields.value) },
		{
			label: `${fields.data?.doctype ?? "Record"} fields`,
			items: matches(recordFields.value),
		},
	].filter((group) => group.items.length);
});

async function download() {
	if (requesting.value || !picked.value.size) return;
	requesting.value = true;
	running.value++;
	try {
		await exportList(
			props.list,
			props.params,
			ordered.value.filter((field) => picked.value.has(field.key)).map((field) => field.key),
			format.value,
			// A long list: the page keeps waiting, the dialog need not.
			() => {
				requesting.value = false;
				open.value = false;
			}
		);
		open.value = false;
	} catch (error) {
		showError(error, "Could not export the list");
	} finally {
		requesting.value = false;
		running.value--;
	}
}
</script>

<template>
	<Dialog v-model:open="open" title="Export">
		<div class="flex flex-col gap-4">
			<div class="flex flex-col gap-1.5">
				<span class="text-xs text-ink-gray-5">File type</span>
				<TabButtons v-model="format" :options="FORMATS" class="self-start" />
			</div>

			<div class="flex flex-col gap-1.5">
				<div class="flex items-center justify-between">
					<span class="text-xs text-ink-gray-5">
						Fields · {{ picked.size }} of {{ ordered.length }}
					</span>
					<Button
						variant="ghost"
						size="sm"
						label="Match the page"
						:disabled="!fields.data"
						@click="reset"
					/>
				</div>
				<DebouncedInput v-model="search" icon placeholder="Search fields" />
				<div class="max-h-80 overflow-y-auto rounded-4 border border-outline-gray-2 p-1">
					<DataState
						:loading="fields.pending"
						:error="fields.error?.message"
						title="Could not load the fields"
					>
						<template #skeleton><SkeletonList :rows="6" /></template>
						<div class="flex flex-col">
							<label
								v-if="fields.data"
								class="flex cursor-pointer items-center gap-2 rounded-4 border-b border-outline-gray-1 px-2 py-1.5 hover:bg-surface-gray-2"
							>
								<Checkbox
									:model-value="allPicked"
									:indeterminate="picked.size > 0 && !allPicked"
									@update:model-value="pickAll"
								/>
								<span class="text-base font-medium text-ink-gray-8"
									>Select all</span
								>
							</label>
							<p v-if="!groups.length" class="px-2 py-3 text-sm text-ink-gray-5">
								No field matches "{{ search }}".
							</p>
							<div v-for="group in groups" :key="group.label" class="flex flex-col">
								<span class="px-2 pb-1 pt-2 text-xs text-ink-gray-5">{{
									group.label
								}}</span>
								<label
									v-for="field in group.items"
									:key="field.key"
									class="flex cursor-pointer items-center gap-2 rounded-4 px-2 py-1.5 hover:bg-surface-gray-2"
								>
									<Checkbox
										:model-value="picked.has(field.key)"
										@update:model-value="
											(on) => toggle(field.key, Boolean(on))
										"
									/>
									<span class="truncate text-base text-ink-gray-8">{{
										field.label
									}}</span>
								</label>
							</div>
						</div>
					</DataState>
				</div>
			</div>
		</div>

		<template #actions>
			<div class="flex justify-end gap-2">
				<Button label="Cancel" :disabled="requesting" @click="open = false" />
				<Button
					variant="solid"
					icon-left="lucide-download"
					label="Download"
					:disabled="!picked.size || !fields.data"
					:loading="requesting"
					@click="download"
				/>
			</div>
		</template>
	</Dialog>
</template>
