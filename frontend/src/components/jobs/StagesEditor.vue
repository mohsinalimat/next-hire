<script lang="ts">
import type { StageRow as Row } from "../../data/jobForm";

/** Why a stage's time limit cannot be saved, or null. Empty or 0 is no limit. */
export function limitProblem(row: Row): string | null {
	const days = row.time_limit;
	return days == null || (Number.isInteger(days) && days >= 0)
		? null
		: "The time limit must be a whole number of days, 1 or more.";
}

/** The first stage that cannot be saved, as "Stage 2: …", or "". */
export function stagesError(rows: Row[]): string {
	const index = rows.findIndex((row) => limitProblem(row));
	return index < 0 ? "" : `Stage ${index + 1}: ${limitProblem(rows[index])}`;
}
</script>

<script setup lang="ts">
import { computed, nextTick, ref, toRaw } from "vue";
import { Badge, Button, Checkbox, Dropdown, Select, TextInput } from "frappe-ui";
import LinkCombobox from "../LinkCombobox.vue";
import StageRowDetails from "./StageRowDetails.vue";
import { INTERVIEW_STAGE, INTERVIEW_TYPE } from "../../constants";
import { plural } from "../../data/format";
import { TIME_LIMITS, timeLimitLabel, type StageRow } from "../../data/jobForm";

// The one editor of a job's stages: the job form's Stages tab and the Hiring plan's
// Edit stages both use it. Drag a row by its grip (or Move up and down) to reorder,
// tick rows to set their time limit or remove them together, as on the Job Detail board.
const props = defineProps<{
	disabled?: boolean;
	/** Candidates in each stage now, by stage name: shows the Now column (the Hiring plan). */
	counts?: Record<string, number | null> | null;
	/** Of those, how many are past the time limit, by stage name: a red badge in the Now column. */
	overdue?: Record<string, number | null> | null;
}>();
const rows = defineModel<StageRow[]>({ required: true });

const keys = new WeakMap<StageRow, number>();
let nextKey = 0;
function keyOf(row: StageRow) {
	const raw = toRaw(row);
	let key = keys.get(raw);
	if (key === undefined) keys.set(raw, (key = nextKey++));
	return key;
}
const items = computed(() => rows.value.map((row) => ({ row, key: keyOf(row) })));
const showCounts = computed(() => Boolean(props.counts));
function countOf(row: StageRow): number | null {
	return row.stage ? props.counts?.[row.stage] ?? null : null;
}
function overdueOf(row: StageRow): number {
	return row.stage ? props.overdue?.[row.stage] ?? 0 : 0;
}

function emptyRow(): StageRow {
	return {
		stage: null,
		time_limit: null,
		interview_type: null,
		team: null,
		candidate_email_template: null,
		team_email_template: null,
	};
}

function add() {
	rows.value = [...rows.value, emptyRow()];
}

function update(index: number, patch: Partial<StageRow>) {
	const next = [...rows.value];
	const row = { ...next[index], ...patch };
	keys.set(toRaw(row), keyOf(next[index]));
	next[index] = row;
	rows.value = next;
}

/** Moves the row at `from` so it ends up at index `to` of the new list. */
function move(from: number, to: number) {
	const next = [...rows.value];
	const [row] = next.splice(from, 1);
	next.splice(Math.max(0, Math.min(to, next.length)), 0, row);
	rows.value = next;
}

function duplicate(index: number) {
	const next = [...rows.value];
	next.splice(index + 1, 0, { ...next[index] });
	rows.value = next;
}

// The last removal, until Undo or the next one: the rows and where they were.
const removed = ref<{ rows: { row: StageRow; at: number }[]; text: string } | null>(null);
// Stages that could not be removed: candidates are still in them.
const blocked = ref<string | null>(null);
function removeKeys(gone: number[]) {
	const picked = items.value
		.map(({ row, key }, at) => ({ row, key, at }))
		.filter((item) => gone.includes(item.key));
	// A stage with candidates in the process stays: they move to another stage first.
	// The server refuses it too, so a job form without the counts cannot do it either.
	const waiting = picked.filter(({ row }) => (countOf(row) ?? 0) > 0);
	blocked.value = waiting.length
		? waiting
				.map(({ row }) =>
					countOf(row) === 1
						? `Move the candidate in ${row.stage} to another stage first.`
						: `Move the ${countOf(row)} candidates in ${
								row.stage
						  } to another stage first.`
				)
				.join(" ")
		: null;
	const taken = picked.filter(({ row }) => !(countOf(row) ?? 0));
	if (!taken.length) return;
	const keys = taken.map(({ key }) => key);
	removed.value = {
		rows: taken.map(({ row, at }) => ({ row, at })),
		text: `Removed ${taken.map(({ row }) => row.stage || "a new stage").join(", ")}.`,
	};
	rows.value = rows.value.filter((row) => !keys.includes(keyOf(row)));
	selected.value = selected.value.filter((key) => !keys.includes(key));
}
function undoRemove() {
	if (!removed.value) return;
	const next = [...rows.value];
	for (const { row, at } of removed.value.rows) next.splice(at, 0, row);
	rows.value = next;
	removed.value = null;
}

// Ticked rows, by key, for Set time limit and Remove.
const selected = ref<number[]>([]);
const allSelected = computed(
	() => items.value.length > 0 && selected.value.length === items.value.length
);
function selectAll(value: boolean) {
	selected.value = value ? items.value.map((item) => item.key) : [];
}
function select(key: number, value: boolean) {
	selected.value = value
		? [...selected.value, key]
		: selected.value.filter((other) => other !== key);
}
const bulkLimits = computed(() =>
	TIME_LIMITS.map((days) => ({
		label: timeLimitLabel(days),
		onClick: () =>
			(rows.value = rows.value.map((row) =>
				selected.value.includes(keyOf(row)) ? keep(row, { time_limit: days || null }) : row
			)),
	}))
);
/** A changed copy of a row that keeps the row's key. */
function keep(row: StageRow, patch: Partial<StageRow>): StageRow {
	const copy = { ...row, ...patch };
	keys.set(toRaw(copy), keyOf(row));
	return copy;
}

// The rows whose details are open, by key.
const open = ref<number[]>([]);
function toggle(key: number) {
	open.value = open.value.includes(key)
		? open.value.filter((other) => other !== key)
		: [...open.value, key];
}

// Time limit: the board's presets, or Custom for any number of days.
const CUSTOM = "custom";
const custom = ref<number[]>([]);
function limitChoice(row: StageRow, key: number): string {
	if (custom.value.includes(key)) return CUSTOM;
	return TIME_LIMITS.includes(row.time_limit ?? 0) ? String(row.time_limit ?? 0) : CUSTOM;
}
const limitOptions = [
	...TIME_LIMITS.map((days) => ({ label: timeLimitLabel(days), value: String(days) })),
	{ label: "Custom", value: CUSTOM },
];
function pickLimit(index: number, key: number, value: unknown) {
	if (value === CUSTOM) {
		custom.value = [...custom.value, key];
		return;
	}
	custom.value = custom.value.filter((other) => other !== key);
	update(index, { time_limit: Number(value) || null });
}
// Days a candidate may stay in a stage. Empty or 0 is no limit. Any other number that is
// not a whole number of days stays as typed, so the form says so instead of changing it.
function setLimit(index: number, value: unknown) {
	const days = value === "" || value == null ? NaN : Number(value);
	update(index, { time_limit: Number.isNaN(days) ? null : days || null });
}

function actions(index: number, key: number) {
	const last = index === rows.value.length - 1;
	return [
		{
			group: "Stage",
			hideLabel: true,
			options: [
				{
					label: open.value.includes(key) ? "Hide details" : "Edit details",
					icon: "lucide-pencil",
					onClick: () => toggle(key),
				},
				{
					label: "Move up",
					icon: "lucide-arrow-up",
					disabled: index === 0,
					onClick: () => move(index, index - 1),
				},
				{
					label: "Move down",
					icon: "lucide-arrow-down",
					disabled: last,
					onClick: () => move(index, index + 1),
				},
				{ label: "Duplicate", icon: "lucide-copy", onClick: () => duplicate(index) },
			],
		},
		{
			group: "Remove",
			hideLabel: true,
			options: [
				{
					label: "Remove stage",
					icon: "lucide-trash-2",
					theme: "red" as const,
					onClick: () => removeKeys([key]),
				},
			],
		},
	];
}

// Drag a row by its grip to change the order. Arrow keys on the grip do the same.
const dragging = ref<number | null>(null);
// The row under the pointer, and whether the drop goes after it (lower half) or before.
const over = ref<{ key: number; after: boolean } | null>(null);

// The drag starts on the grip, but the whole row is what moves, so it is the drag image.
function onDragStart(event: DragEvent, key: number) {
	dragging.value = key;
	const handle = event.currentTarget as HTMLElement;
	const row = handle.closest<HTMLElement>("[data-stage-row]");
	if (!event.dataTransfer || !row) return;
	event.dataTransfer.effectAllowed = "move";
	// Firefox starts a drag only when it carries data.
	event.dataTransfer.setData("text/plain", String(key));
	const grip = handle.getBoundingClientRect();
	const box = row.getBoundingClientRect();
	event.dataTransfer.setDragImage(
		row,
		event.clientX - box.left || grip.left - box.left,
		event.clientY - box.top || grip.top - box.top
	);
}

function onDragOver(event: DragEvent, key: number) {
	if (dragging.value === null) return;
	event.preventDefault();
	if (event.dataTransfer) event.dataTransfer.dropEffect = "move";
	const box = (event.currentTarget as HTMLElement).getBoundingClientRect();
	over.value = { key, after: event.clientY > box.top + box.height / 2 };
}

function onDragLeave(event: DragEvent, key: number) {
	const into = event.relatedTarget as Node | null;
	if (into && (event.currentTarget as HTMLElement).contains(into)) return;
	if (over.value?.key === key) over.value = null;
}

function onDrop() {
	const from = items.value.findIndex((item) => item.key === dragging.value);
	const target = over.value;
	endDrag();
	if (from < 0 || !target) return;
	let to = items.value.findIndex((item) => item.key === target.key);
	if (to < 0) return;
	if (target.after) to += 1;
	// The row leaves its place first, so a drop below it lands one index higher.
	if (from < to) to -= 1;
	if (to !== from) move(from, to);
}

function endDrag() {
	dragging.value = over.value = null;
}

// The drop line, unless the drop would leave the row where it is.
function dropLine(index: number, key: number): "before" | "after" | null {
	if (dragging.value === null || over.value?.key !== key || dragging.value === key) return null;
	const from = items.value.findIndex((item) => item.key === dragging.value);
	if (over.value.after) return from === index + 1 ? null : "after";
	return from === index - 1 ? null : "before";
}

const root = ref<HTMLElement | null>(null);
async function onHandleKey(event: KeyboardEvent, index: number, key: number) {
	if (event.key === "ArrowUp" && index > 0) move(index, index - 1);
	else if (event.key === "ArrowDown" && index < rows.value.length - 1) move(index, index + 1);
	else return;
	event.preventDefault();
	await nextTick();
	root.value?.querySelector<HTMLElement>(`[data-stage-handle="${key}"]`)?.focus();
}

// Check, grip, #, Stage, Interview, Time limit, [Now], menu. On a phone the interview
// and the time limit go under the stage.
const GRID = computed(() =>
	showCounts.value
		? "grid grid-cols-[1.25rem_1.5rem_1.25rem_minmax(0,1fr)_1.75rem] items-center gap-x-2 gap-y-2 sm:grid-cols-[1.25rem_1.5rem_1.25rem_minmax(0,1fr)_minmax(0,0.9fr)_9.5rem_7rem_1.75rem]"
		: "grid grid-cols-[1.25rem_1.5rem_1.25rem_minmax(0,1fr)_1.75rem] items-center gap-x-2 gap-y-2 sm:grid-cols-[1.25rem_1.5rem_1.25rem_minmax(0,1fr)_minmax(0,0.9fr)_9.5rem_1.75rem]"
);
const INDEX = "text-sm tabular-nums text-ink-gray-5";
const PHONE_LABEL = "text-xs text-ink-gray-5 sm:hidden";
</script>

<template>
	<div ref="root" class="flex flex-col">
		<div
			v-if="!items.length"
			class="flex flex-col items-center gap-1 rounded-4 border border-dashed border-outline-gray-2 px-4 py-8 text-center"
		>
			<span class="lucide-list-ordered size-5 text-ink-gray-4" aria-hidden="true" />
			<p class="mt-1 text-base font-medium text-ink-gray-8">No stages yet</p>
			<p class="text-p-sm text-ink-gray-5">
				Add the steps a candidate goes through, in order. New candidates start in the first
				stage.
			</p>
		</div>

		<div v-else role="table" aria-label="Stages" class="flex flex-col">
			<div
				v-if="!props.disabled"
				class="flex min-h-9 flex-wrap items-center gap-2 border-b border-outline-gray-1 pb-1.5"
			>
				<Checkbox
					:model-value="allSelected"
					aria-label="Select every stage"
					@update:model-value="(value) => selectAll(Boolean(value))"
				/>
				<span v-if="!selected.length" class="text-sm text-ink-gray-5">
					{{ plural(items.length, "stage") }}
				</span>
				<template v-else>
					<span class="text-sm text-ink-gray-8">{{ selected.length }} selected</span>
					<Dropdown :options="bulkLimits">
						<Button
							size="sm"
							icon-left="lucide-clock"
							icon-right="lucide-chevron-down"
							label="Set time limit"
						/>
					</Dropdown>
					<Button
						size="sm"
						theme="red"
						icon-left="lucide-trash-2"
						label="Remove"
						@click="removeKeys(selected)"
					/>
					<Button size="sm" variant="ghost" label="Clear" @click="selected = []" />
				</template>
			</div>

			<div
				role="row"
				:class="GRID"
				class="border-b border-outline-gray-1 py-1.5 text-sm text-ink-gray-5 max-sm:hidden"
			>
				<span role="columnheader" aria-label="Select" />
				<span role="columnheader" aria-label="Order" />
				<span role="columnheader" :class="INDEX">#</span>
				<span role="columnheader">Stage</span>
				<span role="columnheader">Interview</span>
				<span role="columnheader">Time limit</span>
				<span v-if="showCounts" role="columnheader" class="text-right">Now</span>
				<span role="columnheader" aria-label="Actions" />
			</div>

			<div
				v-for="({ row, key }, index) in items"
				:key="key"
				role="row"
				data-stage-row
				:class="[
					GRID,
					dragging === key ? 'opacity-50' : '',
					selected.includes(key) ? 'bg-surface-gray-1' : '',
				]"
				class="relative border-b border-outline-gray-1 py-2"
				@dragover="onDragOver($event, key)"
				@dragleave="onDragLeave($event, key)"
				@drop.prevent="onDrop"
			>
				<span
					v-if="dropLine(index, key)"
					aria-hidden="true"
					class="pointer-events-none absolute inset-x-0 z-10 h-0.5 rounded-full bg-surface-gray-7"
					:class="dropLine(index, key) === 'after' ? '-bottom-px' : '-top-px'"
				/>

				<span role="cell" class="flex justify-center">
					<Checkbox
						v-if="!props.disabled"
						:model-value="selected.includes(key)"
						:aria-label="`Select stage ${index + 1}`"
						@update:model-value="(value) => select(key, Boolean(value))"
					/>
				</span>

				<span role="cell" class="flex justify-center">
					<button
						v-if="!props.disabled"
						type="button"
						draggable="true"
						title="Drag to reorder"
						:data-stage-handle="key"
						class="flex size-6 cursor-grab items-center justify-center rounded-2 text-ink-gray-6 hover:bg-surface-gray-2 hover:text-ink-gray-6 focus-visible:outline focus-visible:outline-2 focus-visible:outline-outline-gray-4 active:cursor-grabbing"
						:aria-label="`Move ${row.stage || 'stage'} (stage ${
							index + 1
						}). Drag, or press the up and down arrows.`"
						@dragstart="onDragStart($event, key)"
						@dragend="endDrag"
						@keydown="onHandleKey($event, index, key)"
					>
						<span class="lucide-grip-vertical size-4" aria-hidden="true" />
					</button>
				</span>

				<span
					role="cell"
					:class="INDEX"
					:title="index === 0 ? 'New candidates start in this stage' : undefined"
					>{{ index + 1 }}</span
				>

				<span role="cell" class="min-w-0">
					<LinkCombobox
						:model-value="row.stage"
						:doctype="INTERVIEW_STAGE"
						class="w-full"
						required
						placeholder="Pick a stage"
						:disabled="props.disabled"
						@update:model-value="(value) => update(index, { stage: value })"
					/>
				</span>

				<span class="col-start-4 flex min-w-0 items-center gap-2 sm:contents">
					<span role="cell" class="min-w-0 flex-1">
						<span :class="PHONE_LABEL" class="mb-1 block">Interview</span>
						<LinkCombobox
							:model-value="row.interview_type"
							:doctype="INTERVIEW_TYPE"
							placeholder="No interview"
							:disabled="props.disabled"
							@update:model-value="
								(value) => update(index, { interview_type: value })
							"
						/>
					</span>
					<span
						role="cell"
						class="flex w-36 shrink-0 items-center gap-1 max-sm:flex-wrap sm:w-auto"
					>
						<span :class="PHONE_LABEL" class="w-full">Time limit</span>
						<Select
							:model-value="limitChoice(row, key)"
							:options="limitOptions"
							class="min-w-0 flex-1"
							:disabled="props.disabled"
							:aria-label="`Time limit of stage ${index + 1}`"
							@update:model-value="(value) => pickLimit(index, key, value)"
						/>
						<TextInput
							v-if="limitChoice(row, key) === CUSTOM"
							type="number"
							min="1"
							step="1"
							:model-value="row.time_limit || ''"
							placeholder="Days"
							class="w-16 shrink-0"
							:disabled="props.disabled"
							:aria-label="`Time limit of stage ${index + 1}, in days`"
							:aria-invalid="Boolean(limitProblem(row))"
							@update:model-value="(value: string) => setLimit(index, value)"
						/>
					</span>
					<span
						v-if="showCounts"
						role="cell"
						class="flex items-center justify-end gap-1.5 tabular-nums max-sm:hidden"
					>
						<Badge
							v-if="overdueOf(row)"
							theme="red"
							size="sm"
							:label="`${overdueOf(row)} overdue`"
						/>
						<span
							:class="countOf(row) ? 'text-ink-gray-8' : 'text-ink-gray-6'"
							:title="
								countOf(row)
									? `${plural(countOf(row)!, 'candidate')} in this stage now`
									: undefined
							"
							>{{ countOf(row) ?? (row.stage ? 0 : "—") }}</span
						>
					</span>
				</span>

				<!-- Pinned to the last column: a cell with a set row is placed before the others,
					 so without a set column it would take the first one. -->
				<span role="cell" class="col-start-5 row-start-1 sm:[grid-column:-2/-1]">
					<Dropdown v-if="!props.disabled" :options="actions(index, key)" align="end">
						<Button
							variant="ghost"
							icon="lucide-ellipsis"
							:aria-label="`Actions for stage ${index + 1}`"
						/>
					</Dropdown>
					<Button
						v-else
						variant="ghost"
						:icon="open.includes(key) ? 'lucide-chevron-up' : 'lucide-chevron-down'"
						:aria-label="`${open.includes(key) ? 'Hide' : 'Show'} details of stage ${
							index + 1
						}`"
						:aria-expanded="open.includes(key)"
						@click="toggle(key)"
					/>
				</span>

				<p
					v-if="limitProblem(row)"
					role="alert"
					class="col-span-full text-p-sm text-ink-red-6 sm:col-start-4 sm:col-end-[-2]"
				>
					{{ limitProblem(row) }}
				</p>

				<div
					v-if="open.includes(key)"
					role="cell"
					class="col-span-full pb-2 pt-1 sm:col-start-4 sm:col-end-[-2]"
				>
					<StageRowDetails
						:row="row"
						:index="index"
						:disabled="props.disabled"
						@update="(patch) => update(index, patch)"
					/>
				</div>
			</div>
		</div>

		<div
			v-if="blocked"
			role="alert"
			class="mt-2 flex items-center gap-3 rounded-4 bg-surface-red-1 px-3 py-2 text-p-sm text-ink-red-7"
		>
			<span class="lucide-circle-alert size-4 shrink-0" aria-hidden="true" />
			<span class="min-w-0 flex-1">{{ blocked }}</span>
			<Button
				size="sm"
				variant="ghost"
				icon="lucide-x"
				aria-label="Dismiss"
				@click="blocked = null"
			/>
		</div>
		<div
			v-if="removed"
			role="status"
			class="mt-2 flex items-center gap-3 rounded-4 bg-surface-amber-1 px-3 py-2 text-p-sm text-ink-amber-8"
		>
			<span class="lucide-trash-2 size-4 shrink-0" aria-hidden="true" />
			<span class="min-w-0 flex-1">{{ removed.text }}</span>
			<Button size="sm" label="Undo" @click="undoRemove" />
		</div>

		<div v-if="!props.disabled" class="pt-2">
			<Button variant="ghost" icon-left="lucide-plus" label="Add stage" @click="add" />
		</div>
	</div>
</template>
