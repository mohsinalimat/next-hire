<script setup lang="ts">
import { computed, shallowRef, watch } from "vue";
import { CodeEditor, CodeEditorContent, CodeKit } from "frappe-ui/code-editor";
import { showError } from "../../data/notify";
import type { RecordField } from "../../data/records";

const props = withDefaults(defineProps<{ field: RecordField; disabled?: boolean }>(), {
	disabled: false,
});
const value = defineModel<string>({ required: true });

type Language = typeof CodeKit["extension"];
type LanguageKey = "html" | "json" | "markdown";

const LANGUAGES: Record<LanguageKey, () => Promise<Language>> = {
	html: async () => (await import("@codemirror/lang-html")).html(),
	json: async () => (await import("@codemirror/lang-json")).json(),
	markdown: async () => (await import("@codemirror/lang-markdown")).markdown(),
};
const LANGUAGE_BY_TYPE: Record<string, LanguageKey> = {
	"HTML Editor": "html",
	JSON: "json",
	"Markdown Editor": "markdown",
};
const LANGUAGE_BY_OPTION: Record<string, LanguageKey> = {
	html: "html",
	jinja: "html",
	json: "json",
	markdown: "markdown",
};
const KIT = CodeKit.configure({ lineNumbers: {} });

const languageKey = computed<LanguageKey | undefined>(() => {
	const byType = Object.hasOwn(LANGUAGE_BY_TYPE, props.field.fieldtype)
		? LANGUAGE_BY_TYPE[props.field.fieldtype]
		: undefined;
	if (byType) return byType;
	const option = typeof props.field.options === "string" ? props.field.options : "";
	const key = option.trim().toLowerCase();
	return Object.hasOwn(LANGUAGE_BY_OPTION, key) ? LANGUAGE_BY_OPTION[key] : undefined;
});

const language = shallowRef<Language | null>(null);
watch(
	languageKey,
	async (key) => {
		language.value = null;
		try {
			if (!key) return;
			const loaded = await LANGUAGES[key]();
			if (key === languageKey.value) language.value = loaded;
		} catch (error) {
			showError(error, "Could not load the code highlighting");
		}
	},
	{ immediate: true }
);

const extensions = computed(() => (language.value ? [KIT, language.value] : [KIT]));
</script>

<template>
	<CodeEditor v-model="value" :extensions="extensions" :editable="!disabled">
		<CodeEditorContent class="max-h-96 min-h-40 w-full min-w-0" />
	</CodeEditor>
</template>
