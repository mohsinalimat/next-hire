<script setup lang="ts">
import { computed } from "vue";
import {
	Button,
	Combobox,
	DatePicker,
	DateRangePicker,
	DateTimePicker,
	MultiSelect,
	Popover,
	Select,
	TextInput,
} from "frappe-ui";
import LinkCombobox from "./LinkCombobox.vue";
import LinkMultiSelect from "./LinkMultiSelect.vue";
import {
	IS_OPTIONS,
	LIST_OPERATORS,
	TIMESPAN_OPTIONS,
	TREE_OPERATORS,
	type FilterField,
	type FilterRow,
} from "../data/filters";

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

type ValueControl = "is" | "timespan" | "range" | "list" | "tree" | FilterField["control"];
const DAY_OPERATORS = [">", "<", ">=", "<="];

function controlOf(row: FilterRow): ValueControl {
	if (row.operator === "is") return "is";
	if (row.operator === "timespan") return "timespan";
	if (row.operator === "between") return "range";
	if (LIST_OPERATORS.includes(row.operator)) return "list";
	if (TREE_OPERATORS.includes(row.operator)) return "tree";
	const control = fieldOf(row.field).control;
	// Before, After, On or before and On or after compare whole days, as their labels say.
	if (control === "datetime" && DAY_OPERATORS.includes(row.operator)) return "date";
	return control;
}

function setOperator(index: number, operator: string) {
	const row = rows.value[index];
	const keep = controlOf(row) === controlOf({ ...row, operator });
	update(index, { operator, value: keep ? row.value : "" });
}

function range(value: string): [string, string] | [] {
	const [start, end] = value.split(",");
	return start && end ? [start, end] : [];
}

/** A list value is sent as "a,b,c". */
function list(value: string): string[] {
	return value ? value.split(",").filter(Boolean) : [];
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
							class="flex size-5 items-center justify-center rounded-2 bg-surface-base text-xs font-medium text-ink-gray-8 shadow-sm"
						>
							{{ applied }}
						</span>
					</template>
				</Button>
			</template>
			<template #default>
				<div
					class="flex flex-col gap-3 px-3 py-3"
					:class="rows.length ? 'w-[min(44rem,calc(100vw-2rem))]' : 'w-80'"
				>
					<div
						v-for="(row, index) in rows"
						:key="index"
						class="flex items-center gap-2 max-sm:flex-wrap"
					>
						<span class="w-12 shrink-0 text-end text-base text-ink-gray-5">
							{{ index ? "and" : "Where" }}
						</span>
						<div class="w-44 shrink-0">
							<Combobox
								:model-value="row.field"
								:options="fieldOptions(row.field)"
								trigger="button"
								class="w-full"
								aria-label="Field"
								@update:model-value="(key) => setField(index, key)"
							/>
						</div>
						<div class="w-44 shrink-0">
							<Select
								:model-value="row.operator"
								:options="fieldOf(row.field).operators"
								class="w-full"
								aria-label="Operator"
								@update:model-value="
									(operator) => setOperator(index, String(operator))
								"
							/>
						</div>
						<div class="min-w-0 flex-1 max-sm:basis-full">
							<Select
								v-if="controlOf(row) === 'is'"
								:model-value="row.value || null"
								:options="IS_OPTIONS"
								placeholder="Pick one"
								class="w-full"
								:aria-label="fieldOf(row.field).label"
								@update:model-value="
									(value) => update(index, { value: String(value ?? '') })
								"
							/>
							<Select
								v-else-if="controlOf(row) === 'timespan'"
								:model-value="row.value || null"
								:options="TIMESPAN_OPTIONS"
								placeholder="Pick a period"
								class="w-full"
								:aria-label="fieldOf(row.field).label"
								@update:model-value="
									(value) => update(index, { value: String(value ?? '') })
								"
							/>
							<DateRangePicker
								v-else-if="controlOf(row) === 'range'"
								:model-value="range(row.value)"
								placeholder="Pick a range"
								class="w-full"
								aria-label="Date range"
								@update:model-value="
									(value) => update(index, { value: value.join(',') })
								"
							/>
							<LinkMultiSelect
								v-else-if="controlOf(row) === 'list' && fieldOf(row.field).doctype"
								:model-value="list(row.value)"
								:doctype="fieldOf(row.field).doctype!"
								@update:model-value="
									(values: string[]) => update(index, { value: values.join(',') })
								"
							/>
							<MultiSelect
								v-else-if="
									controlOf(row) === 'list' &&
									(fieldOf(row.field).options ?? []).length
								"
								:model-value="list(row.value)"
								:options="fieldOf(row.field).options ?? []"
								placeholder="Pick values"
								class="w-full"
								:aria-label="fieldOf(row.field).label"
								@update:model-value="
									(values) => update(index, { value: values.join(',') })
								"
							/>
							<TextInput
								v-else-if="controlOf(row) === 'list'"
								:model-value="row.value"
								placeholder="Values, separated by commas"
								class="w-full"
								:aria-label="fieldOf(row.field).label"
								@update:model-value="
									(value) => update(index, { value: String(value ?? '') })
								"
							/>
							<TextInput
								v-else-if="controlOf(row) === 'text'"
								:model-value="row.value"
								:placeholder="fieldOf(row.field).placeholder ?? 'Type to filter'"
								class="w-full"
								:aria-label="fieldOf(row.field).label"
								@update:model-value="
									(value) => update(index, { value: String(value ?? '') })
								"
							/>
							<TextInput
								v-else-if="controlOf(row) === 'number'"
								:model-value="row.value"
								type="number"
								:placeholder="fieldOf(row.field).placeholder ?? 'Type a number'"
								class="w-full"
								:aria-label="fieldOf(row.field).label"
								@update:model-value="
									(value) => update(index, { value: String(value ?? '') })
								"
							/>
							<Select
								v-else-if="controlOf(row) === 'select'"
								:model-value="row.value || null"
								:options="fieldOf(row.field).options ?? []"
								:placeholder="fieldOf(row.field).placeholder ?? 'Pick a value'"
								class="w-full"
								:aria-label="fieldOf(row.field).label"
								@update:model-value="
									(value) => update(index, { value: String(value ?? '') })
								"
							/>
							<Combobox
								v-else-if="controlOf(row) === 'combobox'"
								:model-value="row.value || null"
								:options="fieldOf(row.field).options ?? []"
								:loading="fieldOf(row.field).loading"
								trigger="button"
								:placeholder="fieldOf(row.field).placeholder ?? 'Pick a value'"
								empty-text="Nothing to pick"
								class="w-full"
								:aria-label="fieldOf(row.field).label"
								@update:model-value="
									(value) => update(index, { value: String(value ?? '') })
								"
							/>
							<LinkCombobox
								:actions="false"
								v-else-if="
									(controlOf(row) === 'link' || controlOf(row) === 'tree') &&
									fieldOf(row.field).doctype
								"
								:model-value="row.value || null"
								:doctype="fieldOf(row.field).doctype!"
								:limit="5"
								required
								:placeholder="fieldOf(row.field).placeholder ?? 'Pick a value'"
								@update:model-value="
									(value: string | null) => update(index, { value: value ?? '' })
								"
							/>
							<DatePicker
								v-else-if="controlOf(row) === 'date'"
								:model-value="row.value.slice(0, 10)"
								placeholder="Pick a date"
								class="w-full"
								aria-label="Date"
								@update:model-value="(value) => update(index, { value })"
							/>
							<DateTimePicker
								v-else-if="controlOf(row) === 'datetime'"
								:model-value="row.value"
								placeholder="Pick a date and time"
								class="w-full"
								aria-label="Date and time"
								@update:model-value="(value) => update(index, { value })"
							/>
							<TextInput
								v-else
								:model-value="row.value"
								placeholder="Type to filter"
								class="w-full"
								:aria-label="fieldOf(row.field).label"
								@update:model-value="
									(value) => update(index, { value: String(value ?? '') })
								"
							/>
						</div>
						<Button
							variant="ghost"
							class="shrink-0"
							aria-label="Remove filter"
							@click="remove(index)"
						>
							<span class="lucide-x size-3.5" aria-hidden="true" />
						</Button>
					</div>
					<p
						v-if="!rows.length"
						class="flex h-7 items-center px-1 text-sm text-ink-gray-5"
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
