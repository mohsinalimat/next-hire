<script setup lang="ts">
import { computed, ref } from "vue";
import { Button, Dialog, call, toast } from "frappe-ui";
import SelectionBar from "../SelectionBar.vue";
import type { DocTypeName } from "../../constants";
import { canCancel, canDelete, canSubmit } from "../../data/boot";
import { showError } from "../../data/notify";

// The bulk actions of a list of records, through Desk's own APIs, which check each
// record's permission and run its hooks: Delete, and Submit and Cancel for a submittable
// doctype. Each shows only when the user has that permission on the doctype.
const props = defineProps<{
	doctype: DocTypeName;
	/** Every loaded row is checked. */
	allSelected: boolean;
	/** A record's docstatus (0 draft, 1 submitted, 2 cancelled), for Submit and Cancel. */
	docstatus?: (name: string) => number | null | undefined;
}>();
const selection = defineModel<string[]>({ required: true });
const emit = defineEmits<{ selectAll: []; done: [] }>();

const DELETE_ITEMS = "frappe.desk.reportview.delete_items";
const BULK_ACTION = "frappe.desk.doctype.bulk_update.bulk_update.submit_cancel_or_update_docs";
// Desk runs bigger batches in the background and does not tell the page when they end,
// so the page sends batches Desk answers at once: 10 deletes, 19 submits or cancels.
const BATCH = { delete: 10, submit: 19, cancel: 19 } as const;
// The docstatus each action applies to. Delete takes drafts and cancelled records.
const APPLIES = {
	delete: (status: number) => status !== 1,
	submit: (status: number) => status === 0,
	cancel: (status: number) => status === 1,
};
const VERBS = { delete: "Delete", submit: "Submit", cancel: "Cancel" } as const;
const DONE = { delete: "Deleted", submit: "Submitted", cancel: "Cancelled" } as const;
const MESSAGES = {
	delete: "These records are deleted for good. A record that other records still link to is kept.",
	submit: "Submitted records can no longer be changed, only cancelled.",
	cancel: "Cancelled records stay, but can no longer be changed.",
} as const;
const ICONS = {
	delete: "lucide-trash-2",
	submit: "lucide-check",
	cancel: "lucide-circle-x",
} as const;
// Said when no selected record is in the state the action needs.
const NONE = {
	delete: "Submitted records cannot be deleted. Cancel them first.",
	submit: "Only drafts can be submitted.",
	cancel: "Only submitted records can be cancelled.",
} as const;
type Action = keyof typeof BATCH;

/** The selected records an action applies to, by their docstatus when it is known. */
function targets(action: Action): string[] {
	if (!props.docstatus) return selection.value;
	return selection.value.filter((name) => APPLIES[action](props.docstatus!(name) ?? 0));
}

const actions = computed(() =>
	(
		[
			props.docstatus && canSubmit(props.doctype) ? "submit" : null,
			props.docstatus && canCancel(props.doctype) ? "cancel" : null,
			canDelete(props.doctype) ? "delete" : null,
		] as (Action | null)[]
	)
		.filter((action): action is Action => Boolean(action))
		.map((action) => ({
			label: VERBS[action],
			icon: ICONS[action],
			onClick: () => {
				if (targets(action).length) asking.value = action;
				else toast.info(NONE[action]);
			},
		}))
);

const asking = ref<Action | null>(null);
const running = ref(false);
const askOpen = computed({
	get: () => asking.value !== null,
	set: (open: boolean) => {
		if (!open && !running.value) asking.value = null;
	},
});
const askNames = computed(() => (asking.value ? targets(asking.value) : []));

async function run() {
	const action = asking.value;
	if (!action) return;
	const names = targets(action);
	running.value = true;
	const failed: string[] = [];
	try {
		for (let start = 0; start < names.length; start += BATCH[action]) {
			const batch = names.slice(start, start + BATCH[action]);
			const answer =
				action === "delete"
					? await call(DELETE_ITEMS, {
							doctype: props.doctype,
							items: JSON.stringify(batch),
					  })
					: await call(BULK_ACTION, {
							doctype: props.doctype,
							docnames: JSON.stringify(batch),
							action,
					  });
			failed.push(...((answer as string[] | null) ?? []));
		}
		const done = names.length - failed.length;
		if (done) toast.success(`${DONE[action]} ${done} ${props.doctype}`);
		if (failed.length)
			showError(
				`Could not ${VERBS[action].toLowerCase()} ${failed.join(
					", "
				)}. A record still linked to others, or submitted, cannot be deleted.`,
				`Could not ${VERBS[action].toLowerCase()} some records`
			);
		selection.value = failed;
	} catch (error) {
		showError(error, `Could not ${VERBS[action].toLowerCase()} the records`);
	} finally {
		running.value = false;
		asking.value = null;
		emit("done");
	}
}
</script>

<template>
	<SelectionBar
		v-if="actions.length"
		:count="selection.length"
		noun="record"
		:actions="actions"
		:all-selected="allSelected"
		:busy="running"
		@select-all="emit('selectAll')"
		@clear="selection = []"
	/>
	<Dialog
		v-model:open="askOpen"
		:title="asking ? `${VERBS[asking]} ${askNames.length} ${doctype}?` : ''"
		:dismissible="!running"
	>
		<Dialog.Description class="-mt-2 text-p-base text-ink-gray-6">
			{{ asking ? MESSAGES[asking] : "" }}
		</Dialog.Description>
		<p class="mt-2 truncate text-p-sm text-ink-gray-5" :title="askNames.join(', ')">
			{{ askNames.join(", ") }}
		</p>

		<template #actions>
			<div class="flex justify-end gap-2">
				<Button label="Keep them" :disabled="running" @click="askOpen = false" />
				<Button
					v-if="asking"
					variant="solid"
					:theme="asking === 'submit' ? 'gray' : 'red'"
					:label="VERBS[asking]"
					:loading="running"
					@click="run"
				/>
			</div>
		</template>
	</Dialog>
</template>
