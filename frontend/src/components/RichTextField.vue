<script setup lang="ts">
import {
	Bold,
	BulletList,
	Editor,
	EditorContent,
	EditorFixedMenu,
	HeadingGroup,
	InsertLink,
	Italic,
	OrderedList,
	RichTextKit,
	Separator,
	type TiptapEditor,
} from "frappe-ui/editor";

withDefaults(
	defineProps<{
		label: string;
		disabled?: boolean;
		placeholder?: string;
		minHeight?: string;
	}>(),
	{
		disabled: false,
		placeholder: "",
		minHeight: "min-h-60",
	}
);
const emit = defineEmits<{ edited: [] }>();
const value = defineModel<string | null>({ required: true });

const NBSP = /&nbsp;|\u00a0/g;
function pasteWithSpaces(event: ClipboardEvent, editor: TiptapEditor | null) {
	const html = event.clipboardData?.getData("text/html") ?? "";
	const cleaned = html.replace(NBSP, " ");
	if (!editor || cleaned === html) return;
	event.preventDefault();
	event.stopPropagation();
	emit("edited");
	editor.chain().focus().insertContent(cleaned).run();
}

const extensions = [RichTextKit.configure({ heading: { levels: [2, 3] } })];
const toolbar = [
	HeadingGroup,
	Separator,
	Bold,
	Italic,
	Separator,
	BulletList,
	OrderedList,
	Separator,
	InsertLink,
];
</script>

<template>
	<Editor
		v-slot="{ editor }"
		v-model="value"
		:extensions="extensions"
		:editable="!disabled"
		:placeholder="placeholder"
	>
		<div
			class="rounded-4 border border-outline-gray-2"
			@beforeinput="emit('edited')"
			@keydown.capture="emit('edited')"
			@cut.capture="emit('edited')"
			@drop.capture="emit('edited')"
			@paste.capture="pasteWithSpaces($event, editor)"
		>
			<EditorFixedMenu
				v-if="!disabled"
				:items="toolbar"
				class="flex-wrap border-b border-outline-gray-2 p-1"
				@mousedown="emit('edited')"
			/>
			<EditorContent
				role="textbox"
				aria-multiline="true"
				:aria-label="label"
				:aria-readonly="disabled || undefined"
				class="prose prose-sm max-h-[50vh] max-w-none overflow-y-auto px-3 py-2"
				:class="minHeight"
			/>
		</div>
	</Editor>
</template>
