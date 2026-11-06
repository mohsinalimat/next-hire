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
 * too, two number fields side by side (a range, such as the expected salary), saved
 * together when the editor closes. It saves with `frappe.client.set_value`, so Frappe
 * checks the permissions and validates.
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

// Saves of every field of the page run one after the other: two at once (Tab from
// one field to the next) each load the candidate, and the second save then finds the
// record changed by the first and refuses ("has been modified after you have opened it").
let lastSave: Promise<unknown> = Promise.resolve();
function queued<T>(run: () => Promise<T>): Promise<T> {
	const next = lastSave.then(run, run);
	lastSave = next.catch(() => undefined);
	return next;
}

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
/** The typed text as the field's value: null when empty, a number for a number field. */
function parsed(edit: FieldEdit, typed: string): string | number | null {
	if (typed === "") return null;
	return edit.kind === "number" ? Number(typed) : typed;
}
async function save(edit: FieldEdit | null | undefined) {
	if (!edit || saving.value) return;
	const typed = draft.value.trim();
	if (typed === text(edit.value)) return;
	const value = parsed(edit, typed);
	if (typeof value === "number" && !Number.isFinite(value)) {
		showError(`${props.label} must be a number.`, `Could not save ${props.label}`);
		draft.value = text(edit.value);
		return;
	}
	saving.value = true;
	try {
		const own = edit.save;
		if (own) await queued(() => own(value));
		else await setValues({ [edit.field]: value });
		emit("saved");
	} catch (error) {
		showError(error, `Could not save ${props.label}`);
		draft.value = text(edit.value);
	} finally {
		saving.value = false;
	}
}
function setValues(values: Record<string, string | number | null>) {
	return queued(() =>
		call("frappe.client.set_value", {
			doctype: DocType.JOB_APPLICANT,
			name: props.applicant,
			fieldname: values,
		})
	);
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
// opens its two fields. Leaving both (or Enter) saves the two bounds together, in one
// call, and shows the text again: a Min saved on its own could pass a Max it is above.
// A Max under the Min is refused with a message under the fields, which stay open.
const editingRange = ref(false);
const rangeError = ref<string | null>(null);
const range = ref<HTMLElement | null>(null);
async function openRange() {
	editingRange.value = true;
	rangeError.value = null;
	await nextTick();
	range.value?.querySelector("input")?.focus();
}
function leaveRange(event: FocusEvent) {
	if (range.value?.contains(event.relatedTarget as Node | null)) return;
	saveRange();
}
function cancelRange() {
	if (saving.value) return;
	draft.value = text(props.edit?.value);
	draft2.value = text(props.pair?.value);
	rangeError.value = null;
	editingRange.value = false;
}
async function saveRange() {
	const edit = props.edit;
	const pair = props.pair;
	if (!edit || !pair || saving.value) return;
	const typed = [draft.value.trim(), draft2.value.trim()];
	const [low, high] = [parsed(edit, typed[0]), parsed(pair, typed[1])];
	if ([low, high].some((value) => typeof value === "number" && !Number.isFinite(value))) {
		rangeError.value = "Min and Max must be numbers.";
		return;
	}
	if (typeof low === "number" && typeof high === "number" && high < low) {
		rangeError.value = "Max must be at least Min.";
		return;
	}
	rangeError.value = null;
	if (typed[0] === text(edit.value) && typed[1] === text(pair.value)) {
		editingRange.value = false;
		return;
	}
	saving.value = true;
	try {
		await setValues({ [edit.field]: low, [pair.field]: high });
		emit("saved");
	} catch (error) {
		showError(error, `Could not save ${props.label}`);
		draft.value = text(edit.value);
		draft2.value = text(pair.value);
	} finally {
		saving.value = false;
		editingRange.value = false;
	}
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
			class="flex min-w-0 flex-col gap-1"
			@focusout="leaveRange"
			@keydown.esc="cancelRange"
		>
			<span class="flex min-w-0 items-center gap-1.5">
				<TextInput
					v-model="draft"
					class="min-w-0 flex-1"
					:type="inputType(edit)"
					:inputmode="edit.kind === 'number' ? 'decimal' : undefined"
					:disabled="saving"
					placeholder="Min"
					:aria-label="`${label}, minimum`"
					:aria-invalid="rangeError ? true : undefined"
					@input="rangeError = null"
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
					:aria-invalid="rangeError ? true : undefined"
					@input="rangeError = null"
					@keydown.enter="enterBlurs"
				/>
				<Spinner
					v-if="saving"
					class="size-3.5 shrink-0 text-ink-gray-5"
					aria-label="Saving"
				/>
			</span>
			<span v-if="rangeError" class="text-xs text-ink-red-6" role="alert">{{
				rangeError
			}}</span>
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
