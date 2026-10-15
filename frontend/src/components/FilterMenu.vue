<script setup lang="ts">
import { computed } from "vue";
import {
	Button,
	Combobox,
	DatePicker,
	DateRangePicker,
	Popover,
	Select,
	TextInput,
} from "frappe-ui";
import type { FilterField, FilterRow } from "../data/filters";

const props = defineProps<{
	fields: FilterField[];
	/** The page is loading results for the current filters. The Filter button spins. */
	busy?: boolean;
}>();
const emit = defineEmits<{ open: [] }>();

const rows = defineModel<FilterRow[]>({ required: true });

const applied = computed(() => rows.value.filter((row) => row.value).length);

function fieldOf(key: string): FilterField {
	return props.fields.find((field) => field.key === key) ?? props.fields[0];
}

// A field marked `single` is offered only while it has no row.
function fieldOptions(current?: string) {
	return props.fields
		.filter(
			(field) =>
				field.key === current ||
				!field.single ||
				!rows.value.some((row) => row.field === field.key)
		)
		.map((field) => ({ label: field.label, value: field.key }));
}

function add(key: string | number | null | undefined) {
	if (!key) return;
	const field = fieldOf(String(key));
	rows.value = [
		...rows.value,
		{ field: field.key, operator: field.operators[0].value, value: "" },
	];
}

function update(index: number, change: Partial<FilterRow>) {
	rows.value = rows.value.map((row, i) => (i === index ? { ...row, ...change } : row));
}

function setField(index: number, key: string | number | null | undefined) {
	if (!key) return;
	const field = fieldOf(String(key));
	update(index, { field: field.key, operator: field.operators[0].value, value: "" });
}

// A date range is "from,to". Switching between a range and one date clears the value.
function setOperator(index: number, operator: string) {
	const row = rows.value[index];
	const wasRange = row.operator === "between";
	update(index, { operator, value: wasRange === (operator === "between") ? row.value : "" });
}

function range(value: string): [string, string] | [] {
	const [start, end] = value.split(",");
	return start && end ? [start, end] : [];
}

function remove(index: number) {
	rows.value = rows.value.filter((_row, i) => i !== index);
}

function clear() {
	rows.value = [];
}
</script>

<template>
	<div class="flex items-center">
		<Popover align="end" @open="emit('open')">
			<template #trigger>
				<Button
					:loading="busy"
					icon-left="lucide-list-filter"
					label="Filter"
					:class="applied ? 'rounded-e-none' : ''"
				>
					<template v-if="applied" #suffix>
						<span
							class="flex size-5 items-center justify-center rounded-[5px] bg-surface-base text-xs font-medium text-ink-gray-8 shadow-sm"
						>
							{{ applied }}
						</span>
					</template>
				</Button>
			</template>
			<template #default>
				<div class="flex min-w-[25rem] flex-col gap-3 p-1">
					<div v-for="(row, index) in rows" :key="index" class="flex items-center gap-2">
						<span class="w-12 shrink-0 text-end text-base text-ink-gray-5">
							{{ index ? "and" : "Where" }}
						</span>
						<Combobox
							:model-value="row.field"
							:options="fieldOptions(row.field)"
							trigger="button"
							class="w-36"
							aria-label="Field"
							@update:model-value="(key) => setField(index, key)"
						/>
						<Select
							:model-value="row.operator"
							:options="fieldOf(row.field).operators"
							class="w-32"
							aria-label="Operator"
							@update:model-value="
								(operator) => setOperator(index, String(operator))
							"
						/>
						<TextInput
							v-if="fieldOf(row.field).control === 'text'"
							:model-value="row.value"
							:placeholder="fieldOf(row.field).placeholder ?? 'Type to filter'"
							class="w-48"
							:aria-label="fieldOf(row.field).label"
							@update:model-value="
								(value) => update(index, { value: String(value ?? '') })
							"
						/>
						<Select
							v-else-if="fieldOf(row.field).control === 'select'"
							:model-value="row.value || null"
							:options="fieldOf(row.field).options ?? []"
							:placeholder="fieldOf(row.field).placeholder ?? 'Pick a value'"
							class="w-48"
							:aria-label="fieldOf(row.field).label"
							@update:model-value="
								(value) => update(index, { value: String(value ?? '') })
							"
						/>
						<Combobox
							v-else-if="fieldOf(row.field).control === 'combobox'"
							:model-value="row.value || null"
							:options="fieldOf(row.field).options ?? []"
							:loading="fieldOf(row.field).loading"
							trigger="button"
							:placeholder="fieldOf(row.field).placeholder ?? 'Pick a value'"
							empty-text="Nothing to pick"
							class="w-48"
							:aria-label="fieldOf(row.field).label"
							@update:model-value="
								(value) => update(index, { value: String(value ?? '') })
							"
						/>
						<DateRangePicker
							v-else-if="row.operator === 'between'"
							:model-value="range(row.value)"
							placeholder="Pick a range"
							class="w-56"
							aria-label="Date range"
							@update:model-value="
								(value) => update(index, { value: value.join(',') })
							"
						/>
						<DatePicker
							v-else
							:model-value="row.value"
							placeholder="Pick a date"
							class="w-48"
							aria-label="Date"
							@update:model-value="(value) => update(index, { value })"
						/>
						<Button variant="ghost" aria-label="Remove filter" @click="remove(index)">
							<span class="lucide-x size-3.5" aria-hidden="true" />
						</Button>
					</div>
					<p
						v-if="!rows.length"
						class="flex h-7 items-center px-3 text-sm text-ink-gray-5"
					>
						No filters. Choose a field to filter by.
					</p>
					<div class="flex items-center justify-between gap-2">
						<Combobox
							:model-value="null"
							:options="fieldOptions()"
							@update:model-value="add"
						>
							<template #trigger>
								<Button
									variant="ghost"
									icon-left="lucide-plus"
									label="Add filter"
								/>
							</template>
						</Combobox>
						<Button
							v-if="rows.length"
							variant="ghost"
							label="Clear all filters"
							@click="clear"
						/>
					</div>
				</div>
			</template>
		</Popover>
		<Button
			v-if="applied"
			variant="subtle"
			class="rounded-s-none border-s border-outline-gray-2"
			aria-label="Clear all filters"
			@click="clear"
		>
			<span class="lucide-x size-3.5" aria-hidden="true" />
		</Button>
	</div>
</template>
