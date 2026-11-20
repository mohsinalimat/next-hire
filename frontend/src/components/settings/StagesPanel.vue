<script setup lang="ts">
import { computed, nextTick, ref } from "vue";
import { Button, Spinner, TextInput } from "frappe-ui";
import { useDebounced } from "../../data/debounce";
import { INTERVIEW_STAGE } from "../../constants";
import { saveSetting, STAGE_PAGE, useStages, type Settings } from "../../data/settings";
import SettingsPage from "./SettingsPage.vue";

defineProps<{ stages: NonNullable<Settings["stages"]> }>();
const emit = defineEmits<{ changed: [] }>();

const busy = ref<string | null>(null);

// The list loads STAGE_PAGE stages at a time; a search asks the server.
const query = ref("");
const search = useDebounced(() => query.value);
const list = useStages(() => search.value);
const rows = computed(() => list.data?.rows ?? []);
const more = computed(() => (list.data ? list.data.total - rows.value.length : 0));

/** After a change: the list and the dialog (its stage count) load again. */
function refresh() {
	list.reload();
	emit("changed");
}

// The new stage row, shown after Add stage.
const adding = ref(false);
const newName = ref("");
const newDescription = ref("");
const newInput = ref<InstanceType<typeof TextInput> | null>(null);

async function startAdding() {
	adding.value = true;
	await nextTick();
	newInput.value?.focus();
}

function stopAdding() {
	adding.value = false;
	newName.value = newDescription.value = "";
}

async function add() {
	const name = newName.value.trim();
	if (!name) return;
	busy.value = "add";
	try {
		const ok = await saveSetting(
			"frappe.client.insert",
			{
				doc: {
					doctype: INTERVIEW_STAGE,
					stage_name: name,
					description: newDescription.value.trim() || null,
				},
			},
			`Added ${name}`
		);
		if (ok) {
			stopAdding();
			refresh();
		}
	} finally {
		busy.value = null;
	}
}

// A description is edited in place: click it, then Enter or leaving the field saves, Escape cancels.
const editing = ref<string | null>(null);
const draft = ref("");
const editInput = ref<InstanceType<typeof TextInput>[]>([]);

async function startEditing(row: { name: string; description: string | null }) {
	editing.value = row.name;
	draft.value = row.description ?? "";
	await nextTick();
	editInput.value[0]?.focus();
}

async function saveDescription(name: string) {
	if (editing.value !== name) return;
	editing.value = null;
	const row = rows.value.find((stage) => stage.name === name);
	const description = draft.value.trim();
	if (!row || description === (row.description ?? "")) return;
	busy.value = name;
	try {
		const ok = await saveSetting(
			"frappe.client.set_value",
			{
				doctype: INTERVIEW_STAGE,
				name,
				fieldname: "description",
				value: description || null,
			},
			`Saved ${name}`
		);
		if (ok) refresh();
	} finally {
		busy.value = null;
	}
}

// The stage whose x was clicked: its row asks before the stage is deleted.
const confirming = ref<string | null>(null);
const keepButton = ref<{ $el: HTMLElement }[]>([]);
async function askRemove(name: string) {
	confirming.value = name;
	await nextTick();
	keepButton.value[0]?.$el.focus();
}

async function remove(name: string) {
	confirming.value = null;
	busy.value = name;
	try {
		const ok = await saveSetting(
			"frappe.client.delete",
			{ doctype: INTERVIEW_STAGE, name },
			`Deleted ${name}`
		);
		if (ok) refresh();
	} finally {
		busy.value = null;
	}
}

// On a phone a row is the stage name with its description below. From sm up they are columns.
const INDEX = "hidden w-6 shrink-0 text-right text-sm tabular-nums text-ink-gray-5 sm:block";
const ROW = "flex items-center gap-2.5 border-b border-outline-gray-1";
const CELLS =
	"flex min-w-0 flex-1 flex-col gap-1 sm:grid sm:grid-cols-[minmax(0,14rem)_minmax(0,1fr)] sm:items-center sm:gap-2.5";
</script>

<template>
	<SettingsPage
		title="Hiring stages"
		description="The stages a job can use, in the order they were added. Each job picks its own stages and order. A stage in use cannot be deleted."
	>
		<TextInput
			v-if="stages.total > STAGE_PAGE || query"
			v-model="query"
			placeholder="Search stages"
			class="mt-4 w-full sm:w-64"
			aria-label="Search stages"
		>
			<template #prefix><span class="lucide-search size-4 text-ink-gray-5" /></template>
		</TextInput>
		<div v-if="list.pending" class="flex justify-center py-8">
			<Spinner class="size-5 text-ink-gray-5" aria-label="Loading the stages" />
		</div>
		<div v-else role="table" aria-label="Hiring stages" class="mt-4">
			<div role="row" :class="ROW" class="hidden py-1.5 text-sm text-ink-gray-5 sm:flex">
				<span role="columnheader" class="w-6 shrink-0 text-right">#</span>
				<span :class="CELLS">
					<span role="columnheader">Stage</span>
					<span role="columnheader">Description</span>
				</span>
				<span role="columnheader" class="w-7 shrink-0" aria-label="Actions" />
			</div>
			<p v-if="!rows.length && !adding" class="py-6 text-center text-base text-ink-gray-6">
				{{
					search
						? `No stage matches “${search}”.`
						: "No stages yet. Add the steps your jobs go through."
				}}
			</p>
			<div
				v-for="(row, index) in rows"
				:key="row.name"
				role="row"
				:class="ROW"
				class="min-h-11 py-2"
			>
				<span role="cell" :class="INDEX">{{ index + 1 }}</span>
				<span :class="CELLS">
					<span role="cell" class="truncate text-base text-ink-gray-9">{{
						row.name
					}}</span>
					<span role="cell" class="min-w-0">
						<span
							v-if="confirming === row.name"
							class="flex flex-wrap items-center gap-2"
							@keydown.esc.stop="confirming = null"
						>
							<span class="text-sm text-ink-gray-7">Delete {{ row.name }}?</span>
							<Button
								ref="keepButton"
								size="sm"
								label="Keep it"
								@click="confirming = null"
							/>
							<Button
								size="sm"
								variant="solid"
								theme="red"
								label="Delete"
								@click="remove(row.name)"
							/>
						</span>
						<TextInput
							v-else-if="editing === row.name"
							ref="editInput"
							v-model="draft"
							placeholder="What happens in this stage"
							:aria-label="`Description of ${row.name}`"
							@keydown.enter.prevent="saveDescription(row.name)"
							@keydown.esc.stop="editing = null"
							@blur="saveDescription(row.name)"
						/>
						<button
							v-else-if="stages.can_write"
							type="button"
							class="-mx-2 block w-[calc(100%+1rem)] truncate rounded-4 px-2 py-1 text-left text-sm hover:bg-surface-gray-2"
							:class="row.description ? 'text-ink-gray-7' : 'text-ink-gray-6'"
							:aria-label="`Edit the description of ${row.name}`"
							:disabled="busy !== null"
							@click="startEditing(row)"
						>
							{{ row.description || "Add description" }}
						</button>
						<span v-else class="block truncate text-sm text-ink-gray-5">{{
							row.description || "—"
						}}</span>
					</span>
				</span>
				<span role="cell" class="w-7 shrink-0">
					<Button
						v-if="stages.can_delete && confirming !== row.name"
						variant="ghost"
						icon="lucide-x"
						:aria-label="`Delete ${row.name}`"
						:loading="busy === row.name"
						:disabled="busy !== null"
						@click="askRemove(row.name)"
					/>
				</span>
			</div>
			<form v-if="adding" role="row" :class="ROW" class="py-2" @submit.prevent="add">
				<span role="cell" :class="INDEX">{{ stages.total + 1 }}</span>
				<span :class="CELLS">
					<TextInput
						ref="newInput"
						v-model="newName"
						placeholder="Stage name"
						aria-label="New stage name"
						@keydown.esc.stop="stopAdding"
					/>
					<span class="flex gap-2">
						<TextInput
							v-model="newDescription"
							placeholder="Description (optional)"
							class="grow"
							aria-label="New stage description"
							@keydown.esc.stop="stopAdding"
						/>
						<Button
							type="submit"
							variant="solid"
							label="Add"
							:loading="busy === 'add'"
							:disabled="!newName.trim()"
						/>
					</span>
				</span>
				<span role="cell" class="w-7 shrink-0">
					<Button
						variant="ghost"
						icon="lucide-x"
						aria-label="Cancel"
						@click="stopAdding"
					/>
				</span>
			</form>
		</div>
		<Button
			v-if="more > 0"
			variant="ghost"
			:label="`Show ${Math.min(more, STAGE_PAGE)} more`"
			class="-ml-2 mt-3"
			:loading="list.loadingMore"
			@click="list.loadMore()"
		/>
		<Button
			v-if="stages.can_create && !adding && !list.pending"
			variant="ghost"
			label="Add stage"
			icon-left="lucide-plus"
			class="-ml-2 mt-3"
			@click="startAdding"
		/>
	</SettingsPage>
</template>
