<script setup lang="ts">
import { computed, nextTick, ref } from "vue";
import { Button, Checkbox, Dialog, Dropdown, TextInput } from "frappe-ui";
import type { Layout, ListLayout } from "../data/layouts";

const props = defineProps<{ layout: ListLayout }>();

const MAX_TITLE = 60;

type Mode = "new" | "edit";
const dialog = ref<Mode | null>(null);
const editing = ref<Layout | null>(null);
const title = ref("");
const shared = ref(false);
const deleting = ref<Layout | null>(null);
const titleBox = ref<HTMLElement | null>(null);

const current = computed(() => props.layout.current);
const label = computed(() => current.value?.title ?? "Standard");

function item(layout: Layout) {
	return {
		label: layout.title,
		description: layout.name === props.layout.defaultName ? "Default view" : undefined,
		icon: layout.shared ? "lucide-users" : "lucide-layout-grid",
		selected: layout.name === current.value?.name,
		onClick: () => props.layout.apply(layout),
	};
}

const options = computed(() => {
	const mine = props.layout.layouts.filter((layout) => !layout.shared);
	const sharedLayouts = props.layout.layouts.filter((layout) => layout.shared);
	const layout = current.value;
	const isDefault = Boolean(layout) && layout?.name === props.layout.defaultName;
	return [
		{
			group: "Layouts",
			hideLabel: true,
			options: [
				{
					label: "Standard",
					description: props.layout.defaultName ? undefined : "Default view",
					icon: "lucide-list",
					selected: !layout,
					onClick: () => props.layout.apply(null),
				},
				...mine.map(item),
			],
		},
		...(sharedLayouts.length
			? [{ group: "Shared with everyone", options: sharedLayouts.map(item) }]
			: []),
		{
			group: "Actions",
			hideLabel: true,
			options: [
				{
					label: "Save as new layout",
					icon: "lucide-plus",
					onClick: () => openDialog("new"),
				},
				...(layout
					? [
							{
								label: isDefault
									? "Remove from default view"
									: "Make default view",
								icon: "lucide-star",
								onClick: () => props.layout.setDefault(isDefault ? null : layout),
							},
					  ]
					: props.layout.defaultName
					? [
							{
								label: "Make default view",
								icon: "lucide-star",
								onClick: () => props.layout.setDefault(null),
							},
					  ]
					: []),
				...(layout?.editable
					? [
							{
								label: "Rename or share",
								icon: "lucide-pencil",
								onClick: () => openDialog("edit", layout),
							},
							{
								label: "Delete",
								icon: "lucide-trash-2",
								theme: "red" as const,
								onClick: () => (deleting.value = layout),
							},
					  ]
					: []),
			],
		},
	];
});

function openDialog(mode: Mode, layout: Layout | null = null) {
	dialog.value = mode;
	editing.value = layout;
	title.value = layout?.title ?? "";
	shared.value = layout?.shared ?? false;
	nextTick(() => titleBox.value?.querySelector("input")?.focus());
}

const canSubmit = computed(() => Boolean(title.value.trim()) && !props.layout.saving);

async function submit() {
	if (!canSubmit.value) return;
	const name = title.value.trim();
	const done =
		dialog.value === "edit" && editing.value
			? await props.layout.update(editing.value, name, shared.value)
			: await props.layout.saveAs(name, shared.value);
	if (done) dialog.value = null;
}

defineExpose({ saveNew: () => openDialog("new") });

async function confirmDelete() {
	if (deleting.value && (await props.layout.remove(deleting.value))) deleting.value = null;
}
</script>

<template>
	<Dropdown :options="options" align="start">
		<Button
			variant="ghost"
			icon-left="lucide-layout-list"
			:label="label"
			icon-right="lucide-chevron-down"
			:loading="layout.loading"
			:aria-label="`Layout: ${label}`"
			class="max-w-36 sm:max-w-60"
		/>
	</Dropdown>

	<Dialog
		:open="dialog !== null"
		:title="dialog === 'edit' ? 'Edit layout' : 'Save layout'"
		:dismissible="!layout.saving"
		@update:open="(open: boolean) => !open && (dialog = null)"
	>
		<Dialog.Description class="-mt-2 text-p-base text-ink-gray-6">
			{{
				dialog === "edit"
					? "Its filters, sort and columns stay as saved."
					: "Saves the filters, search, sort, view and columns you see now."
			}}
		</Dialog.Description>
		<form class="mt-4 flex flex-col gap-4" @submit.prevent="submit">
			<div ref="titleBox">
				<TextInput
					v-model="title"
					:maxlength="MAX_TITLE"
					placeholder="For example Technical screening"
					aria-label="Layout name"
				/>
			</div>
			<label class="flex cursor-pointer items-center gap-2 text-base text-ink-gray-8">
				<Checkbox v-model="shared" />
				Share with everyone
			</label>
		</form>
		<template #actions>
			<div class="flex justify-end gap-2">
				<Button label="Cancel" :disabled="layout.saving" @click="dialog = null" />
				<Button
					variant="solid"
					label="Save"
					:loading="layout.saving"
					:disabled="!canSubmit"
					@click="submit"
				/>
			</div>
		</template>
	</Dialog>

	<Dialog
		:open="deleting !== null"
		:title="`Delete ${deleting?.title ?? 'layout'}?`"
		:dismissible="!layout.saving"
		@update:open="(open: boolean) => !open && (deleting = null)"
	>
		<Dialog.Description class="-mt-2 text-p-base text-ink-gray-6">
			{{
				deleting?.shared
					? "Everyone loses this shared layout. The candidates and jobs stay as they are."
					: "The candidates and jobs stay as they are."
			}}
			This action cannot be undone.
		</Dialog.Description>
		<template #actions>
			<div class="flex justify-end gap-2">
				<Button label="Cancel" :disabled="layout.saving" @click="deleting = null" />
				<Button
					variant="solid"
					theme="red"
					label="Delete"
					:loading="layout.saving"
					@click="confirmDelete"
				/>
			</div>
		</template>
	</Dialog>
</template>
