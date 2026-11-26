<script setup lang="ts">
import { computed, nextTick, ref } from "vue";
import { Button, Checkbox, Popover } from "frappe-ui";

const props = withDefaults(
	defineProps<{
		/** Every column, in the default order. */
		columns: { key: string; label: string }[];
		/** Columns that always show. */
		fixed?: readonly string[];
	}>(),
	{ fixed: () => [] }
);

const keys = defineModel<string[]>({ required: true });

const labels = computed(() => new Map(props.columns.map((column) => [column.key, column.label])));

const shown = computed(() => keys.value.filter((key) => labels.value.has(key)));
const hiddenKeys = computed(() =>
	props.columns.map((column) => column.key).filter((key) => !keys.value.includes(key))
);
const hidden = computed(() => hiddenKeys.value.length);
const isDefault = computed(
	() => keys.value.join() === props.columns.map((column) => column.key).join()
);

function show(key: string) {
	keys.value = [...shown.value, key];
}

function hide(key: string) {
	keys.value = shown.value.filter((row) => row !== key);
}

function move(from: number, to: number) {
	const next = [...shown.value];
	const [key] = next.splice(from, 1);
	next.splice(to, 0, key);
	keys.value = next;
}

function reset() {
	keys.value = props.columns.map((column) => column.key);
}

// Drag a shown column by its grip to change the order. Arrow keys on the grip do the same.
const dragging = ref<string | null>(null);
const over = ref<{ key: string; after: boolean } | null>(null);

function onDragStart(event: DragEvent, key: string) {
	dragging.value = key;
	const row = (event.currentTarget as HTMLElement).closest<HTMLElement>("[data-column-row]");
	if (!event.dataTransfer || !row) return;
	event.dataTransfer.effectAllowed = "move";
	// Firefox starts a drag only when it carries data.
	event.dataTransfer.setData("text/plain", key);
	const box = row.getBoundingClientRect();
	event.dataTransfer.setDragImage(row, event.clientX - box.left, event.clientY - box.top);
}

function onDragOver(event: DragEvent, key: string) {
	if (dragging.value === null) return;
	event.preventDefault();
	if (event.dataTransfer) event.dataTransfer.dropEffect = "move";
	const box = (event.currentTarget as HTMLElement).getBoundingClientRect();
	over.value = { key, after: event.clientY > box.top + box.height / 2 };
}

function onDragLeave(event: DragEvent, key: string) {
	const into = event.relatedTarget as Node | null;
	if (into && (event.currentTarget as HTMLElement).contains(into)) return;
	if (over.value?.key === key) over.value = null;
}

function onDrop() {
	const from = shown.value.indexOf(dragging.value ?? "");
	const target = over.value;
	endDrag();
	if (from < 0 || !target) return;
	let to = shown.value.indexOf(target.key);
	if (to < 0) return;
	if (target.after) to += 1;
	if (from < to) to -= 1;
	if (to !== from) move(from, to);
}

function endDrag() {
	dragging.value = over.value = null;
}

function dropLine(index: number, key: string): "before" | "after" | null {
	if (dragging.value === null || over.value?.key !== key || dragging.value === key) return null;
	const from = shown.value.indexOf(dragging.value);
	if (over.value.after) return from === index + 1 ? null : "after";
	return from === index - 1 ? null : "before";
}

const list = ref<HTMLElement | null>(null);
async function onHandleKey(event: KeyboardEvent, index: number, key: string) {
	if (event.key === "ArrowUp" && index > 0) move(index, index - 1);
	else if (event.key === "ArrowDown" && index < shown.value.length - 1) move(index, index + 1);
	else return;
	event.preventDefault();
	await nextTick();
	list.value?.querySelector<HTMLElement>(`[data-column-handle="${key}"]`)?.focus();
}
</script>

<template>
	<Popover align="end">
		<template #trigger>
			<!-- One button, so the open panel keeps its anchor when the count shows. -->
			<Button
				:icon="hidden ? undefined : 'lucide-columns-3-cog'"
				:icon-left="hidden ? 'lucide-columns-3-cog' : undefined"
				:label="hidden ? String(hidden) : undefined"
				tooltip="Columns"
				:aria-label="hidden ? `Columns, ${hidden} hidden` : 'Columns'"
			/>
		</template>
		<template #default>
			<div class="flex w-72 flex-col gap-1 p-2">
				<p class="px-2 pb-1 pt-1 text-sm text-ink-gray-5">
					Drag to reorder. Untick to hide a column.
				</p>
				<ul ref="list" class="flex flex-col" aria-label="Shown columns">
					<li
						v-for="(key, index) in shown"
						:key="key"
						data-column-row
						class="relative flex h-8 items-center gap-1 rounded-2 bg-surface-modal pr-2 hover:bg-surface-gray-2"
						:class="dragging === key ? 'opacity-50' : ''"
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
						<button
							type="button"
							draggable="true"
							title="Drag to reorder"
							:data-column-handle="key"
							class="flex size-6 shrink-0 cursor-grab items-center justify-center rounded-2 text-ink-gray-5 hover:text-ink-gray-7 focus-visible:outline focus-visible:outline-2 focus-visible:outline-outline-gray-4 active:cursor-grabbing"
							:aria-label="`Move ${labels.get(key)} (column ${
								index + 1
							}). Drag, or press the up and down arrows.`"
							@dragstart="onDragStart($event, key)"
							@dragend="endDrag"
							@keydown="onHandleKey($event, index, key)"
						>
							<span class="lucide-grip-vertical size-4" aria-hidden="true" />
						</button>
						<label class="flex min-w-0 flex-1 cursor-pointer items-center gap-2">
							<Checkbox
								:model-value="true"
								:disabled="fixed.includes(key)"
								@update:model-value="(on) => !on && hide(key)"
							/>
							<span class="truncate text-base text-ink-gray-8">{{
								labels.get(key)
							}}</span>
							<span v-if="fixed.includes(key)" class="text-xs text-ink-gray-5">
								always
							</span>
						</label>
					</li>
				</ul>
				<template v-if="hiddenKeys.length">
					<p class="px-2 pb-1 pt-2 text-xs font-medium text-ink-gray-5">Hidden</p>
					<ul class="flex flex-col" aria-label="Hidden columns">
						<li
							v-for="key in hiddenKeys"
							:key="key"
							class="flex h-8 items-center gap-1 rounded-2 pr-2 hover:bg-surface-gray-2"
						>
							<span class="size-6 shrink-0" aria-hidden="true" />
							<label class="flex min-w-0 flex-1 cursor-pointer items-center gap-2">
								<Checkbox
									:model-value="false"
									@update:model-value="(on) => on && show(key)"
								/>
								<span class="truncate text-base text-ink-gray-6">{{
									labels.get(key)
								}}</span>
							</label>
						</li>
					</ul>
				</template>
				<div class="border-t border-outline-gray-1 pt-2">
					<Button
						variant="ghost"
						icon-left="lucide-rotate-ccw"
						label="Reset to default"
						:disabled="isDefault"
						class="w-full justify-start"
						@click="reset"
					/>
				</div>
			</div>
		</template>
	</Popover>
</template>
