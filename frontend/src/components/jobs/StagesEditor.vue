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
import { Badge, Button, Checkbox, Dropdown, TabButtons, TextInput } from "frappe-ui";
import LinkCombobox from "../LinkCombobox.vue";
import StageRowDetails from "./StageRowDetails.vue";
import { INTERVIEW_STAGE, INTERVIEW_TYPE } from "../../constants";
import { plural } from "../../data/format";
import { TIME_LIMITS, timeLimitLabel, type StageRow } from "../../data/jobForm";

// The one editor of a job's stages: the job form's Stages tab, the Hiring plan's Edit
// stages and a pipeline template in Setup use it. The stages are a list on the left; the
// picked stage's settings are on the right. Drag a stage by its grip (or Move up and
// down) to reorder, tick stages to set their time limit or remove them together.
const props = defineProps<{
	disabled?: boolean;
	/** Candidates in each stage now, by stage name: shows the count (the Hiring plan). */
	counts?: Record<string, number | null> | null;
	/** Of those, how many are past the time limit, by stage name: a red badge. */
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

const current = ref<number | null>(null);
const picked = computed(() => {
	const index = items.value.findIndex((item) => item.key === current.value);
	const at = index < 0 ? 0 : index;
	const item = items.value[at];
	return item ? { ...item, index: at } : null;
});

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
	const row = emptyRow();
	rows.value = [...rows.value, row];
	current.value = keyOf(row);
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
	const copy = { ...next[index] };
	next.splice(index + 1, 0, copy);
	rows.value = next;
	current.value = keyOf(copy);
}

// The last removal, until Undo or the next one: the rows and where they were.
const removed = ref<{ rows: { row: StageRow; at: number }[]; text: string } | null>(null);
// Stages that could not be removed: candidates are still in them.
const blocked = ref<string | null>(null);
function removeKeys(gone: number[]) {
	const chosen = items.value
		.map(({ row, key }, at) => ({ row, key, at }))
		.filter((item) => gone.includes(item.key));
	// A stage with candidates in the process stays: they move to another stage first.
	// The server refuses it too, so a job form without the counts cannot do it either.
	const waiting = chosen.filter(({ row }) => (countOf(row) ?? 0) > 0);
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
	const taken = chosen.filter(({ row }) => !(countOf(row) ?? 0));
	if (!taken.length) return;
	const takenKeys = taken.map(({ key }) => key);
	const shown = picked.value;
	removed.value = {
		rows: taken.map(({ row, at }) => ({ row, at })),
		text: `Removed ${taken.map(({ row }) => row.stage || "a new stage").join(", ")}.`,
	};
	const remaining = rows.value.filter((row) => !takenKeys.includes(keyOf(row)));
	rows.value = remaining;
	selected.value = selected.value.filter((key) => !takenKeys.includes(key));

	if (shown && takenKeys.includes(shown.key)) {
		const next = remaining[Math.min(shown.index, remaining.length - 1)];
		current.value = next ? keyOf(next) : null;
	}
}
function undoRemove() {
	if (!removed.value) return;
	const next = [...rows.value];
	for (const { row, at } of removed.value.rows) next.splice(at, 0, row);
	rows.value = next;
	current.value = keyOf(removed.value.rows[0].row);
	removed.value = null;
}

// Ticked stages, by key, for Set time limit and Remove.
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

// Time limit: the board's presets, or Custom for any number of days.
const CUSTOM = "custom";
const custom = ref<number[]>([]);
function limitChoice(row: StageRow, key: number): string {
	if (custom.value.includes(key)) return CUSTOM;
	return TIME_LIMITS.includes(row.time_limit ?? 0) ? String(row.time_limit ?? 0) : CUSTOM;
}
const limitOptions = computed(() => [
	...TIME_LIMITS.map((days) => ({
		label: days ? timeLimitLabel(days) : "None",
		value: String(days),
		disabled: props.disabled,
	})),
	{ label: "Custom", value: CUSTOM, disabled: props.disabled },
]);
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

function summary(row: StageRow): string {
	return [
		timeLimitLabel(row.time_limit),
		showCounts.value && row.stage ? `${countOf(row) ?? 0} now` : null,
		row.interview_type,
	]
		.filter(Boolean)
		.join(" · ");
}

// Drag a stage by its grip to change the order. Arrow keys on the grip do the same.
const dragging = ref<number | null>(null);
// The stage under the pointer, and whether the drop goes after it (lower half) or before.
const over = ref<{ key: number; after: boolean } | null>(null);

// The drag starts on the grip, but the whole stage is what moves, so it is the drag image.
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
	// The stage leaves its place first, so a drop below it lands one index higher.
	if (from < to) to -= 1;
	if (to !== from) move(from, to);
}

function endDrag() {
	dragging.value = over.value = null;
}

// The drop line, unless the drop would leave the stage where it is.
function dropLine(index: number, key: number): "before" | "after" | null {
	if (dragging.value === null || over.value?.key !== key || dragging.value === key) return null;
	const from = items.value.findIndex((item) => item.key === dragging.value);
	if (over.value.after) return from === index + 1 ? null : "after";
	return from === index - 1 ? null : "before";
}

const root = ref<HTMLElement | null>(null);
const pane = ref<HTMLElement | null>(null);
// On a phone the settings sit under the list, so a picked stage scrolls them into view.
async function pick(key: number) {
	current.value = key;
	if (window.matchMedia("(min-width: 768px)").matches) return;
	await nextTick();
	pane.value?.scrollIntoView({ block: "start", behavior: "smooth" });
}

async function onHandleKey(event: KeyboardEvent, index: number, key: number) {
	if (event.key === "ArrowUp" && index > 0) move(index, index - 1);
	else if (event.key === "ArrowDown" && index < rows.value.length - 1) move(index, index + 1);
	else return;
	event.preventDefault();
	await nextTick();
	root.value?.querySelector<HTMLElement>(`[data-stage-handle="${key}"]`)?.focus();
}

const CAPTION = "text-xs text-ink-gray-5";
const FIELD = "flex min-w-0 flex-col gap-1.5";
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

		<div
			v-else
			class="grid grid-cols-1 rounded-4 border border-outline-gray-1 md:grid-cols-[17rem_minmax(0,1fr)]"
		>
			<div class="flex min-w-0 flex-col border-outline-gray-1 max-md:border-b md:border-r">
				<div
					v-if="!props.disabled"
					class="flex min-h-10 flex-wrap items-center gap-2 border-b border-outline-gray-1 px-2.5 py-1.5"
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
								icon="lucide-clock"
								:aria-label="`Set the time limit of ${plural(
									selected.length,
									'stage'
								)}`"
								title="Set time limit"
							/>
						</Dropdown>
						<Button
							size="sm"
							theme="red"
							icon="lucide-trash-2"
							:aria-label="`Remove ${plural(selected.length, 'stage')}`"
							title="Remove"
							@click="removeKeys(selected)"
						/>
						<Button size="sm" variant="ghost" label="Clear" @click="selected = []" />
					</template>
				</div>

				<ul class="flex flex-col gap-0.5 p-1.5" aria-label="Stages">
					<li
						v-for="({ row, key }, index) in items"
						:key="key"
						data-stage-row
						class="relative"
						:class="dragging === key ? 'opacity-50' : ''"
						@dragover="onDragOver($event, key)"
						@dragleave="onDragLeave($event, key)"
						@drop.prevent="onDrop"
					>
						<span
							v-if="dropLine(index, key)"
							aria-hidden="true"
							class="pointer-events-none absolute inset-x-1 z-10 h-0.5 rounded-full bg-surface-gray-7"
							:class="dropLine(index, key) === 'after' ? '-bottom-px' : '-top-px'"
						/>
						<div
							class="flex items-start gap-1.5 rounded-4 px-1.5 py-1.5"
							:class="
								picked?.key === key
									? 'bg-surface-gray-3'
									: selected.includes(key)
									? 'bg-surface-gray-1 hover:bg-surface-gray-2'
									: 'hover:bg-surface-gray-2'
							"
						>
							<Checkbox
								v-if="!props.disabled"
								class="mt-0.5"
								:model-value="selected.includes(key)"
								:aria-label="`Select stage ${index + 1}`"
								@update:model-value="(value) => select(key, Boolean(value))"
							/>
							<button
								v-if="!props.disabled"
								type="button"
								draggable="true"
								title="Drag to reorder"
								:data-stage-handle="key"
								class="flex h-5 w-4 shrink-0 cursor-grab items-center justify-center rounded-2 text-ink-gray-5 hover:text-ink-gray-7 focus-visible:outline focus-visible:outline-2 focus-visible:outline-outline-gray-4 active:cursor-grabbing"
								:aria-label="`Move ${row.stage || 'stage'} (stage ${
									index + 1
								}). Drag, or press the up and down arrows.`"
								@dragstart="onDragStart($event, key)"
								@dragend="endDrag"
								@keydown="onHandleKey($event, index, key)"
							>
								<span class="lucide-grip-vertical size-4" aria-hidden="true" />
							</button>
							<button
								type="button"
								class="flex min-w-0 flex-1 items-start gap-1.5 rounded-2 text-left focus-visible:outline focus-visible:outline-2 focus-visible:outline-outline-gray-4"
								:aria-current="picked?.key === key ? 'true' : undefined"
								@click="pick(key)"
							>
								<span
									class="w-4 shrink-0 text-right text-sm tabular-nums text-ink-gray-5"
									>{{ index + 1 }}</span
								>
								<span class="flex min-w-0 flex-1 flex-col gap-0.5">
									<span
										class="truncate text-base"
										:class="row.stage ? 'text-ink-gray-8' : 'text-ink-gray-5'"
										:title="row.stage || undefined"
										>{{ row.stage || "Pick a stage" }}</span
									>
									<span
										class="truncate text-sm text-ink-gray-5"
										:title="summary(row)"
										>{{ summary(row) }}</span
									>
									<span
										v-if="overdueOf(row) || limitProblem(row)"
										class="flex flex-wrap gap-1"
									>
										<Badge
											v-if="overdueOf(row)"
											theme="red"
											size="sm"
											:label="`${overdueOf(row)} overdue`"
										/>
										<Badge
											v-if="limitProblem(row)"
											theme="red"
											size="sm"
											label="Check the time limit"
										/>
									</span>
								</span>
							</button>
						</div>
					</li>
				</ul>

				<div v-if="!props.disabled" class="px-1.5 pb-1.5">
					<Button
						variant="ghost"
						icon-left="lucide-plus"
						label="Add stage"
						@click="add"
					/>
				</div>
			</div>

			<section
				v-if="picked"
				ref="pane"
				class="flex min-w-0 scroll-mt-4 flex-col gap-4 p-4"
				:aria-label="`Stage ${picked.index + 1}: ${picked.row.stage || 'new stage'}`"
			>
				<div class="flex flex-wrap items-center gap-2">
					<h3
						class="min-w-0 truncate text-lg font-medium text-ink-gray-8"
						:title="picked.row.stage || undefined"
					>
						{{ picked.row.stage || "New stage" }}
					</h3>
					<Badge size="sm" :label="`Stage ${picked.index + 1}`" />
					<Badge
						v-if="overdueOf(picked.row)"
						theme="red"
						size="sm"
						:label="`${overdueOf(picked.row)} overdue`"
					/>
					<span
						v-if="showCounts && picked.row.stage"
						class="ms-auto text-sm tabular-nums text-ink-gray-6"
						>{{ plural(countOf(picked.row) ?? 0, "candidate") }} now</span
					>
				</div>
				<p
					v-if="picked.index === 0"
					class="rounded-4 bg-surface-blue-1 px-3 py-2 text-p-sm text-ink-blue-7"
				>
					New candidates start in this stage.
				</p>

				<div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
					<label :class="FIELD">
						<span :class="CAPTION">Stage</span>
						<LinkCombobox
							:model-value="picked.row.stage"
							:doctype="INTERVIEW_STAGE"
							required
							placeholder="Pick a stage"
							:disabled="props.disabled"
							@update:model-value="(value) => update(picked!.index, { stage: value })"
						/>
					</label>
					<label :class="FIELD">
						<span :class="CAPTION">Interview</span>
						<LinkCombobox
							:model-value="picked.row.interview_type"
							:doctype="INTERVIEW_TYPE"
							placeholder="No interview"
							:disabled="props.disabled"
							@update:model-value="
								(value) => update(picked!.index, { interview_type: value })
							"
						/>
					</label>
				</div>

				<div
					:class="FIELD"
					role="group"
					:aria-label="`Time limit of stage ${picked.index + 1}`"
				>
					<span :class="CAPTION" aria-hidden="true">Time limit</span>
					<div class="flex flex-wrap items-center gap-2">
						<!-- Scrolls sideways on a phone, where the seven choices do not fit. -->
						<div class="max-w-full overflow-x-auto">
							<TabButtons
								:model-value="limitChoice(picked.row, picked.key)"
								:options="limitOptions"
								@update:model-value="
									(value: string | number) => pickLimit(picked!.index, picked!.key, value)
								"
							/>
						</div>
						<TextInput
							v-if="limitChoice(picked.row, picked.key) === CUSTOM"
							type="number"
							min="1"
							step="1"
							:model-value="picked.row.time_limit || ''"
							placeholder="Days"
							class="w-20"
							:disabled="props.disabled"
							:aria-label="`Time limit of stage ${picked.index + 1}, in days`"
							:aria-invalid="Boolean(limitProblem(picked.row))"
							@update:model-value="(value: string) => setLimit(picked!.index, value)"
						/>
					</div>
					<p
						v-if="limitProblem(picked.row)"
						role="alert"
						class="text-p-sm text-ink-red-6"
					>
						{{ limitProblem(picked.row) }}
					</p>
					<p v-else class="text-p-sm text-ink-gray-5">
						{{
							picked.row.time_limit
								? `A candidate in this stage for more than ${timeLimitLabel(
										picked.row.time_limit
								  )} shows as overdue, and the team gets a reminder.`
								: "Candidates can stay in this stage as long as needed."
						}}
					</p>
				</div>

				<StageRowDetails
					:row="picked.row"
					:index="picked.index"
					:disabled="props.disabled"
					@update="(patch) => update(picked!.index, patch)"
				/>

				<div
					v-if="!props.disabled"
					class="flex flex-wrap justify-end gap-1 border-t border-outline-gray-1 pt-3"
				>
					<Button
						variant="ghost"
						icon-left="lucide-arrow-up"
						label="Move up"
						:disabled="picked.index === 0"
						@click="move(picked.index, picked.index - 1)"
					/>
					<Button
						variant="ghost"
						icon-left="lucide-arrow-down"
						label="Move down"
						:disabled="picked.index === items.length - 1"
						@click="move(picked.index, picked.index + 1)"
					/>
					<Button
						variant="ghost"
						icon-left="lucide-copy"
						label="Duplicate"
						@click="duplicate(picked.index)"
					/>
					<Button
						variant="ghost"
						theme="red"
						icon-left="lucide-trash-2"
						label="Remove stage"
						@click="removeKeys([picked.key])"
					/>
				</div>
			</section>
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

		<div v-if="!props.disabled && !items.length" class="pt-2">
			<Button variant="ghost" icon-left="lucide-plus" label="Add stage" @click="add" />
		</div>
	</div>
</template>
