<script setup lang="ts">
import { computed, ref, toRaw } from "vue";
import { Button, Dropdown, TextInput } from "frappe-ui";
import LinkCombobox from "../LinkCombobox.vue";
import StageRowDetails from "./StageRowDetails.vue";
import { INTERVIEW_STAGE, INTERVIEW_TYPE } from "../../constants";
import type { StageRow } from "../../data/jobForm";

const props = defineProps<{ disabled?: boolean }>();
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

function remove(index: number) {
	rows.value = rows.value.filter((_row, at) => at !== index);
}

// The rows whose details are open, by key.
const open = ref<number[]>([]);
function toggle(key: number) {
	open.value = open.value.includes(key)
		? open.value.filter((other) => other !== key)
		: [...open.value, key];
}

// Days a candidate may stay in a stage, typed as a whole number. Empty or 0 is no limit.
function setLimit(index: number, value: unknown) {
	const day = Math.max(0, Math.floor(Number(value)));
	update(index, { time_limit: Number.isFinite(day) && day > 0 ? day : null });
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
					label: "Remove",
					icon: "lucide-trash-2",
					theme: "red" as const,
					onClick: () => remove(index),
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

function onHandleKey(event: KeyboardEvent, index: number) {
	if (event.key === "ArrowUp" && index > 0) move(index, index - 1);
	else if (event.key === "ArrowDown" && index < rows.value.length - 1) move(index, index + 1);
	else return;
	event.preventDefault();
}

const GRID =
	"grid grid-cols-[1.5rem_1.25rem_minmax(0,1fr)_1.75rem] items-center gap-x-2 gap-y-2 sm:grid-cols-[1.5rem_1.25rem_minmax(0,1fr)_8rem_9rem_1.75rem]";
const INDEX = "text-right text-sm tabular-nums text-ink-gray-5";
</script>

<template>
	<div class="flex flex-col">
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
				role="row"
				:class="GRID"
				class="border-b border-outline-gray-1 pb-1.5 text-sm text-ink-gray-5 max-sm:hidden"
			>
				<span role="columnheader" aria-label="Order" />
				<span role="columnheader" :class="INDEX">#</span>
				<span role="columnheader">Stage</span>
				<span role="columnheader">Interview</span>
				<span role="columnheader">Time limit</span>
				<span role="columnheader" aria-label="Actions" />
			</div>

			<div
				v-for="({ row, key }, index) in items"
				:key="key"
				role="row"
				data-stage-row
				:class="[GRID, dragging === key ? 'opacity-50' : '']"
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
					<button
						v-if="!props.disabled"
						type="button"
						draggable="true"
						title="Drag to reorder"
						class="flex size-6 cursor-grab items-center justify-center rounded-2 text-ink-gray-4 hover:bg-surface-gray-2 hover:text-ink-gray-6 focus-visible:outline focus-visible:outline-2 focus-visible:outline-outline-gray-4 active:cursor-grabbing"
						:aria-label="`Move ${row.stage || 'stage'} (stage ${
							index + 1
						}). Drag, or press the up and down arrows.`"
						@dragstart="onDragStart($event, key)"
						@dragend="endDrag"
						@keydown="onHandleKey($event, index)"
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

				<!-- On a phone this is one cell under the stage; from sm up its two cells are columns. -->
				<span class="col-start-3 flex min-w-0 items-center gap-2 sm:contents">
					<span role="cell" class="min-w-0 flex-1">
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
					<span role="cell" class="w-36 shrink-0 sm:w-auto">
						<TextInput
							type="number"
							min="0"
							step="1"
							:model-value="row.time_limit || ''"
							placeholder="No limit"
							class="w-full"
							:disabled="props.disabled"
							:aria-label="`Time limit of stage ${index + 1}, in days`"
							@update:model-value="(value: string) => setLimit(index, value)"
						>
							<template #suffix>
								<span class="text-sm text-ink-gray-5">days</span>
							</template>
						</TextInput>
					</span>
				</span>

				<span role="cell" class="col-start-4 row-start-1 sm:col-start-6">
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

				<div
					v-if="open.includes(key)"
					role="cell"
					class="col-span-full pb-2 pt-1 sm:col-start-3 sm:col-end-6"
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

		<div v-if="!props.disabled" class="pt-2">
			<Button variant="ghost" icon-left="lucide-plus" label="Add stage" @click="add" />
		</div>
	</div>
</template>
