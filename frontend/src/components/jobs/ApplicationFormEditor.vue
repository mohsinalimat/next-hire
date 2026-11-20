<script setup lang="ts">
import { computed, ref } from "vue";
import { Button, Checkbox, Dropdown, Select, Textarea, TextInput } from "frappe-ui";
import LinkCombobox from "../LinkCombobox.vue";
import SettingsField from "../settings/SettingsField.vue";
import {
	CHOICE_TYPES,
	LAYOUT_TYPES,
	QUESTION_TYPES,
	questionProblem,
	type QuestionRow,
} from "../../data/jobForm";

const props = defineProps<{
	disabled?: boolean;
	/** Job Applicant fields an answer can be saved to. */
	applicantFields: { fieldname: string; label: string }[];
}>();
const rows = defineModel<QuestionRow[]>({ required: true });

const expanded = ref(new Set<number>());

const typeOptions = QUESTION_TYPES.map((type) => ({ label: type, value: type }));
// Select values cannot be empty, so "kept with the application only" uses this one.
const NOT_SAVED = "__not_saved__";
const saveOptions = computed(() => [
	{ label: "Kept with the application only", value: NOT_SAVED },
	...props.applicantFields.map((field) => ({
		label: `${field.label} (${field.fieldname})`,
		value: field.fieldname,
	})),
]);

function saveTargetOptions(row: QuestionRow) {
	// A field the list leaves out (for example a hidden one) still shows as chosen.
	const known = props.applicantFields.some((field) => field.fieldname === row.applicant_field);
	return row.applicant_field && !known
		? [...saveOptions.value, { label: row.applicant_field, value: row.applicant_field }]
		: saveOptions.value;
}

function isLayout(row: QuestionRow) {
	return LAYOUT_TYPES.includes(row.fieldtype);
}

function hasChoices(row: QuestionRow) {
	return CHOICE_TYPES.includes(row.fieldtype);
}

function add() {
	rows.value = [
		...rows.value,
		{
			label: null,
			fieldtype: "Text",
			required: 0,
			placeholder: null,
			options: null,
			description: null,
			pattern: null,
			link_doctype: null,
			applicant_field: null,
			read_only: 0,
		},
	];
	expanded.value = new Set([...expanded.value, rows.value.length - 1]);
}

function toggle(index: number) {
	const next = new Set(expanded.value);
	if (next.has(index)) next.delete(index);
	else next.add(index);
	expanded.value = next;
}

/** Moves a row, and its open details with it. */
function move(index: number, by: number) {
	const next = [...rows.value];
	const [row] = next.splice(index, 1);
	next.splice(index + by, 0, row);
	rows.value = next;
	const open = new Set(expanded.value);
	const wasOpen = open.has(index);
	const otherOpen = open.has(index + by);
	open.delete(index);
	open.delete(index + by);
	if (wasOpen) open.add(index + by);
	if (otherOpen) open.add(index);
	expanded.value = open;
}

function remove(index: number) {
	rows.value = rows.value.filter((_row, at) => at !== index);
	expanded.value = new Set(
		[...expanded.value].filter((at) => at !== index).map((at) => (at > index ? at - 1 : at))
	);
}

function actions(index: number) {
	return [
		{
			label: expanded.value.has(index) ? "Hide details" : "Show details",
			icon: "lucide-settings-2",
			onClick: () => toggle(index),
		},
		{
			label: "Move up",
			icon: "lucide-arrow-up",
			disabled: index === 0,
			onClick: () => move(index, -1),
		},
		{
			label: "Move down",
			icon: "lucide-arrow-down",
			disabled: index === rows.value.length - 1,
			onClick: () => move(index, 1),
		},
		{ label: "Remove", icon: "lucide-x", onClick: () => remove(index) },
	];
}

/** A choices question without options: its details stay open so the options can be typed. */
function missingOptions(row: QuestionRow) {
	return hasChoices(row) && !row.options?.trim();
}

function text(value: string) {
	return value.trim() ? value : null;
}
</script>

<template>
	<div role="table" aria-label="Application form" class="flex flex-col">
		<div
			role="row"
			class="flex items-center gap-3 py-1.5 text-sm text-ink-gray-5 max-sm:hidden"
		>
			<span role="columnheader" class="w-6 shrink-0 text-right">#</span>
			<span role="columnheader" class="min-w-0 flex-1">Question</span>
			<span role="columnheader" class="w-36 shrink-0">Type</span>
			<span role="columnheader" class="w-24 shrink-0">Required</span>
			<span role="columnheader" class="w-7 shrink-0" aria-label="Actions" />
		</div>
		<p v-if="!rows.length" class="py-6 text-center text-base text-ink-gray-6">
			No questions yet. Candidates answer only the standard ones.
		</p>
		<div
			v-for="(row, index) in rows"
			:key="index"
			role="row"
			class="flex flex-col gap-3 border-t border-outline-gray-1 py-3"
		>
			<div class="flex items-center gap-3">
				<span
					role="cell"
					class="w-6 shrink-0 text-right text-sm tabular-nums text-ink-gray-5"
					>{{ index + 1 }}</span
				>
				<span role="cell" class="min-w-0 flex-1">
					<TextInput
						:model-value="row.label ?? ''"
						:placeholder="isLayout(row) ? 'Heading' : 'The question'"
						:disabled="props.disabled"
						:aria-label="`Question ${index + 1}`"
						:aria-invalid="!row.label?.trim() || undefined"
						:aria-describedby="
							questionProblem(row) ? `question-problem-${index}` : undefined
						"
						@update:model-value="(value: string) => (row.label = text(value))"
					/>
				</span>
				<span role="cell" class="w-36 shrink-0">
					<Select
						v-model="row.fieldtype"
						class="w-full"
						:options="typeOptions"
						:disabled="props.disabled"
						:aria-label="`Type of question ${index + 1}`"
					/>
				</span>
				<span role="cell" class="w-24 shrink-0">
					<Checkbox
						v-if="!isLayout(row)"
						:model-value="Boolean(row.required)"
						label="Required"
						:disabled="props.disabled"
						@update:model-value="(checked) => (row.required = checked ? 1 : 0)"
					/>
				</span>
				<span role="cell" class="w-7 shrink-0">
					<Dropdown v-if="!props.disabled" :options="actions(index)" align="end">
						<Button
							variant="ghost"
							icon="lucide-ellipsis"
							:aria-label="`Actions for question ${index + 1}`"
						/>
					</Dropdown>
				</span>
			</div>

			<p
				v-if="questionProblem(row)"
				:id="`question-problem-${index}`"
				class="ml-9 text-p-sm text-ink-red-6"
				role="alert"
			>
				{{ questionProblem(row) }}
			</p>

			<div
				v-if="(expanded.has(index) || missingOptions(row)) && !isLayout(row)"
				class="ml-9 grid grid-cols-2 gap-3 pr-10 max-sm:grid-cols-1"
			>
				<SettingsField label="Placeholder">
					<TextInput
						:model-value="row.placeholder ?? ''"
						:disabled="props.disabled"
						@update:model-value="(value: string) => (row.placeholder = text(value))"
					/>
				</SettingsField>
				<SettingsField label="Saved to the applicant">
					<Select
						:model-value="row.applicant_field || NOT_SAVED"
						:options="saveTargetOptions(row)"
						:disabled="props.disabled"
						@update:model-value="
							(value) =>
								(row.applicant_field =
									!value || value === NOT_SAVED ? null : String(value))
						"
					/>
				</SettingsField>
				<SettingsField
					v-if="hasChoices(row)"
					label="Options"
					description="One per line."
					class="col-span-2 max-sm:col-span-1"
				>
					<Textarea
						:model-value="row.options ?? ''"
						:rows="3"
						:disabled="props.disabled"
						:aria-invalid="missingOptions(row) || undefined"
						@update:model-value="
							(value: string) => {
								row.options = text(value);
								expanded = new Set([...expanded, index]);
							}
						"
					/>
				</SettingsField>
				<SettingsField v-if="row.fieldtype === 'Link'" label="Picks from">
					<LinkCombobox
						v-model="row.link_doctype"
						doctype="DocType"
						placeholder="Pick a doctype"
						:disabled="props.disabled"
					/>
				</SettingsField>
				<SettingsField label="Hint" description="Shown under the field.">
					<TextInput
						:model-value="row.description ?? ''"
						:disabled="props.disabled"
						@update:model-value="(value: string) => (row.description = text(value))"
					/>
				</SettingsField>
				<SettingsField
					label="Pattern"
					description="A regular expression the answer must match."
				>
					<TextInput
						:model-value="row.pattern ?? ''"
						:disabled="props.disabled"
						@update:model-value="(value: string) => (row.pattern = text(value))"
					/>
				</SettingsField>
				<Checkbox
					:model-value="Boolean(row.read_only)"
					label="Read only"
					:disabled="props.disabled"
					class="self-end"
					@update:model-value="(checked) => (row.read_only = checked ? 1 : 0)"
				/>
			</div>
		</div>
		<div v-if="!props.disabled" class="border-t border-outline-gray-1 pt-2">
			<Button variant="ghost" icon-left="lucide-plus" label="Add question" @click="add" />
		</div>
	</div>
</template>
