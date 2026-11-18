<script setup lang="ts">
import { computed, ref } from "vue";
import { Badge, Button, call, Checkbox, DatePicker, Dialog, Spinner, Textarea } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonList from "../../../components/skeleton/SkeletonList.vue";
import { MAX_TASKS, TASKS_PAGE, useHomeCall, type Tasks } from "../utils/api";
import { DESK_ROUTE, DocType, TodoStatus } from "../../../constants";
import { boot, canCreate } from "../../../data/boot";
import { openRecord } from "../../../data/recordDialog";
import { daysAgo, shortDate } from "../../../data/format";
import { showError } from "../../../data/notify";

type Task = Tasks["rows"][number];

const limit = ref(TASKS_PAGE);
const tasks = useHomeCall<Tasks>("get_tasks", () => ({ limit: limit.value }));
const shown = computed(() => tasks.data?.rows.length ?? 0);
const canLoadMore = computed(
	() => shown.value < (tasks.data?.total ?? 0) && limit.value < MAX_TASKS
);
const loadingMore = computed(() => tasks.fetching && limit.value > shown.value);
function loadMore() {
	if (!canLoadMore.value || tasks.fetching) return;
	limit.value = Math.min(limit.value + TASKS_PAGE, MAX_TASKS);
}

function onScroll(event: Event) {
	const list = event.target as HTMLElement;
	if (list.scrollHeight - list.scrollTop - list.clientHeight < 40) loadMore();
}

const deskList = `${DESK_ROUTE}/todo?${new URLSearchParams({
	allocated_to: boot.user ?? "",
	status: TodoStatus.OPEN,
})}`;
const canAdd = canCreate(DocType.TODO);
const closing = ref<string | null>(null);

async function close(task: Task) {
	closing.value = task.name;
	try {
		await call("frappe.client.set_value", {
			doctype: DocType.TODO,
			name: task.name,
			fieldname: "status",
			value: TodoStatus.CLOSED,
		});
		tasks.reload();
	} catch (error) {
		showError(error, "Could not close the ToDo");
	} finally {
		closing.value = null;
	}
}

function due(task: Task): { label: string; tone: string } {
	if (!task.date) return { label: "No due date", tone: "text-ink-gray-5" };
	const days = daysAgo(task.date);
	if (days > 0)
		return { label: `Due ${shortDate(task.date)}`, tone: "font-medium text-ink-red-7" };
	if (days === 0) return { label: "Today", tone: "text-ink-gray-7" };
	if (days === -1) return { label: "Tomorrow", tone: "text-ink-gray-5" };
	return { label: `Due ${shortDate(task.date)}`, tone: "text-ink-gray-5" };
}

function reference(task: Task): string | null {
	if (!task.reference_type || !task.reference_name) return null;
	return task.reference_title || `${task.reference_type} ${task.reference_name}`;
}

const adding = ref(false);
const saving = ref(false);
const draft = ref({ description: "", date: "" });

async function addTask() {
	if (!draft.value.description.trim()) return;
	saving.value = true;
	try {
		await call("frappe.client.insert", {
			doc: {
				doctype: DocType.TODO,
				description: draft.value.description.trim(),
				date: draft.value.date || null,
				allocated_to: boot.user,
			},
		});
		adding.value = false;
		draft.value = { description: "", date: "" };
		tasks.reload();
	} catch (error) {
		showError(error, "Could not add the ToDo");
	} finally {
		saving.value = false;
	}
}
</script>

<template>
	<SectionCard title="My ToDos">
		<template v-if="tasks.data?.overdue" #badge>
			<Badge theme="red" :label="`${tasks.data.overdue} overdue`" />
		</template>
		<template #actions>
			<Button
				v-if="tasks.data?.total"
				variant="ghost"
				label="Show all"
				icon-right="lucide-arrow-up-right"
				:href="deskList"
			/>
			<Button
				v-if="canAdd"
				variant="ghost"
				icon-left="lucide-plus"
				label="Add"
				@click="adding = true"
			/>
		</template>
		<DataState
			:loading="tasks.pending"
			:refreshing="tasks.refreshing"
			:error="tasks.error?.message"
			:empty="!tasks.data?.rows.length"
			title="No ToDos"
			description="ToDos assigned to you will show here."
		>
			<template #skeleton><SkeletonList :rows="4" lead="icon" /></template>
			<div class="flex max-h-80 flex-col overflow-y-auto" @scroll.passive="onScroll">
				<div
					v-for="task in tasks.data?.rows"
					:key="task.name"
					class="flex items-start gap-2.5 border-b border-outline-gray-1 py-2.5 last:border-b-0"
				>
					<Spinner
						v-if="closing === task.name"
						class="mt-0.5 size-4 shrink-0 text-ink-gray-5"
						aria-label="Closing the task"
					/>
					<Checkbox
						v-else
						class="mt-0.5"
						:model-value="false"
						:aria-label="`Mark done: ${task.title}`"
						@update:model-value="close(task)"
					/>
					<button
						type="button"
						class="flex min-w-0 grow flex-col gap-1 text-left"
						@click="
							openRecord(
								DocType.TODO,
								task.name,
								tasks.reload,
								undefined,
								'description'
							)
						"
					>
						<span class="text-base text-ink-gray-8">{{
							task.title || "Untitled task"
						}}</span>
						<span v-if="reference(task)" class="truncate text-xs text-ink-gray-5">{{
							reference(task)
						}}</span>
					</button>
					<span class="whitespace-nowrap text-xs" :class="due(task).tone">{{
						due(task).label
					}}</span>
				</div>
				<Button
					v-if="canLoadMore"
					variant="ghost"
					label="Load more"
					class="mt-1 self-start"
					:loading="loadingMore"
					@click="loadMore"
				/>
			</div>
		</DataState>

		<Dialog v-model:open="adding" title="Add a ToDo">
			<div class="flex flex-col gap-4">
				<Textarea
					v-model="draft.description"
					label="ToDo"
					placeholder="What needs doing?"
					:rows="3"
				/>
				<DatePicker
					v-model="draft.date"
					label="Due date"
					placeholder="No due date"
					clearable
				/>
			</div>
			<template #actions>
				<div class="flex justify-end gap-2">
					<Button label="Cancel" @click="adding = false" />
					<Button
						variant="solid"
						label="Add ToDo"
						:loading="saving"
						:disabled="!draft.description.trim()"
						@click="addTask"
					/>
				</div>
			</template>
		</Dialog>
	</SectionCard>
</template>
