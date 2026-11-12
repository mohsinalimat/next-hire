<script setup lang="ts">
import { nextTick, ref, watch } from "vue";
import type { RouteLocationRaw } from "vue-router";
import { call, Spinner, TextInput } from "frappe-ui";
import LinkCombobox from "../../../components/LinkCombobox.vue";
import { DocType } from "../../../constants";
import { showError } from "../../../data/notify";
import type { FieldEdit } from "../utils/api";

/**
 * One row of the profile panel: a label and its value. With `edit`, the value is a
 * field the user changes in place, as on Desk's form: a text or number field saves
 * when it loses focus or on Enter, a link field when a record is picked. With `pair`
 * too, two number fields side by side (a range, such as the expected salary). It
 * saves with `frappe.client.set_value`, so Frappe checks the permissions and validates.
 */
const props = defineProps<{
	label: string;
	/** The value as text, for a field the user cannot edit. */
	display: string | null;
	edit?: FieldEdit | null;
	/** The range's second field, beside `edit`. */
	pair?: FieldEdit | null;
	applicant: string;
	/** Opens this page when the value is clicked (a linked record). */
	to?: RouteLocationRaw | null;
}>();
const emit = defineEmits<{ saved: [] }>();

const text = (value: string | number | null | undefined) => (value == null ? "" : String(value));
const draft = ref("");
const draft2 = ref("");
watch(
	() => props.edit?.value,
	(value) => (draft.value = text(value)),
	{ immediate: true }
);
watch(
	() => props.pair?.value,
	(value) => (draft2.value = text(value)),
	{ immediate: true }
);

const saving = ref(false);
async function save(edit: FieldEdit | null | undefined, which: "first" | "second" = "first") {
	const input = which === "first" ? draft : draft2;
	if (!edit || saving.value) return;
	const typed = input.value.trim();
	if (typed === text(edit.value)) return;
	const value = typed === "" ? null : edit.kind === "number" ? Number(typed) : typed;
	if (edit.kind === "number" && value !== null && !Number.isFinite(value)) {
		showError(`${props.label} must be a number.`, `Could not save ${props.label}`);
		input.value = text(edit.value);
		return;
	}
	saving.value = true;
	try {
		if (edit.save) await edit.save(value);
		else
			await call("frappe.client.set_value", {
				doctype: DocType.JOB_APPLICANT,
				name: props.applicant,
				fieldname: edit.field,
				value,
			});
		emit("saved");
	} catch (error) {
		showError(error, `Could not save ${props.label}`);
		input.value = text(edit.value);
	} finally {
		saving.value = false;
	}
}

// Numbers use a text field with a numeric keyboard: a number field's arrows take room.
const INPUT_TYPES = { text: "text", email: "email", phone: "tel", number: "text" } as const;
const inputType = (edit: FieldEdit) => INPUT_TYPES[edit.kind as keyof typeof INPUT_TYPES];

// A link saves as soon as a record is picked.
function pick(value: string | null) {
	draft.value = value ?? "";
	save(props.edit);
}

// A range shows as text (`display`, such as "INR 120,000 – 200,000 / year"); a click
// opens its two fields, and leaving both shows the text again.
const editingRange = ref(false);
const range = ref<HTMLElement | null>(null);
async function openRange() {
	editingRange.value = true;
	await nextTick();
	range.value?.querySelector("input")?.focus();
}
function leaveRange(event: FocusEvent) {
	if (range.value?.contains(event.relatedTarget as Node | null)) return;
	editingRange.value = false;
}
function cancelRange() {
	draft.value = text(props.edit?.value);
	draft2.value = text(props.pair?.value);
	editingRange.value = false;
}

function enterBlurs(event: KeyboardEvent) {
	(event.target as HTMLInputElement).blur();
}
</script>

<template>
	<dt class="flex min-h-7 items-center text-ink-gray-5">{{ label }}</dt>
	<dd class="min-w-0">
		<LinkCombobox
			v-if="edit?.kind === 'link' && edit.doctype"
			:model-value="draft || null"
			:doctype="edit.doctype"
			:value-label="edit.valueLabel"
			:value-image="edit.valueImage"
			:hiring-first="edit.hiringFirst"
			:disabled="saving"
			placeholder="Not set"
			:aria-label="label"
			@update:model-value="pick"
		/>
		<button
			v-else-if="edit && pair && !editingRange"
			type="button"
			class="flex min-h-7 w-full items-center rounded-3 bg-surface-gray-2 px-2 py-1 text-left hover:bg-surface-gray-3 focus-visible:ring-2 focus-visible:ring-outline-gray-3"
			:class="display ? 'text-ink-gray-8' : 'text-ink-gray-4'"
			:aria-label="`${label}: ${display || 'Not set'}. Edit`"
			@click="openRange"
		>
			<!-- A long range wraps onto the next line. -->
			<span class="min-w-0 break-words">{{ display || "Not set" }}</span>
		</button>
		<span
			v-else-if="edit && pair"
			ref="range"
			class="flex min-w-0 items-center gap-1.5"
			@focusout="leaveRange"
			@keydown.esc="cancelRange"
		>
			<TextInput
				v-model="draft"
				class="min-w-0 flex-1"
				:type="inputType(edit)"
				:inputmode="edit.kind === 'number' ? 'decimal' : undefined"
				:disabled="saving"
				placeholder="Min"
				:aria-label="`${label}, minimum`"
				@blur="save(edit)"
				@keydown.enter="enterBlurs"
			/>
			<span class="text-ink-gray-5" aria-hidden="true">–</span>
			<TextInput
				v-model="draft2"
				class="min-w-0 flex-1"
				:type="inputType(pair)"
				inputmode="decimal"
				:disabled="saving"
				placeholder="Max"
				:aria-label="`${label}, maximum`"
				@blur="save(pair, 'second')"
				@keydown.enter="enterBlurs"
			/>
			<Spinner v-if="saving" class="size-3.5 shrink-0 text-ink-gray-5" aria-label="Saving" />
		</span>
		<TextInput
			v-else-if="edit"
			v-model="draft"
			:type="inputType(edit)"
			:inputmode="edit.kind === 'number' ? 'decimal' : undefined"
			:disabled="saving"
			placeholder="Not set"
			:aria-label="label"
			@blur="save(edit)"
			@keydown.enter="enterBlurs"
		>
			<template v-if="saving" #suffix>
				<Spinner class="size-3.5 text-ink-gray-5" aria-label="Saving" />
			</template>
		</TextInput>
		<RouterLink
			v-else-if="to && display"
			:to="to"
			class="flex min-h-7 items-center break-words text-ink-gray-8 underline decoration-outline-gray-3 underline-offset-2 hover:decoration-ink-gray-5"
			>{{ display }}</RouterLink
		>
		<span
			v-else
			class="flex min-h-7 items-center break-words"
			:class="display ? 'text-ink-gray-8' : 'text-ink-gray-4'"
			>{{ display || "Not set" }}</span
		>
	</dd>
</template>
