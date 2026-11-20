<script setup lang="ts">
import { ref, watch } from "vue";
import { debounce, Spinner, TextInput } from "frappe-ui";

const props = withDefaults(
	defineProps<{
		placeholder?: string;
		/** Milliseconds after the last key. */
		delay?: number;
		/** Shows a search icon in front. */
		icon?: boolean;
		/** Shows a spinner at the end, for a search that is loading. */
		loading?: boolean;
		type?: "text" | "number";
		ariaLabel?: string;
	}>(),
	{
		placeholder: "",
		delay: 300,
		icon: false,
		loading: false,
		type: "text",
		ariaLabel: undefined,
	}
);
const value = defineModel<string>({ required: true });

const typed = ref(value.value);
const commit = debounce((text: string) => (value.value = text.trim()), props.delay);
watch(typed, (text) => commit(text));
watch(value, (next) => {
	if (next !== typed.value.trim()) typed.value = next;
});
</script>

<template>
	<TextInput
		v-model="typed"
		:type="type"
		:placeholder="placeholder"
		:aria-label="ariaLabel ?? (placeholder || undefined)"
	>
		<template v-if="icon" #prefix>
			<span class="lucide-search size-3.5 text-ink-gray-5" aria-hidden="true" />
		</template>
		<template v-if="loading" #suffix>
			<Spinner class="size-3.5 text-ink-gray-5" aria-label="Searching" />
		</template>
	</TextInput>
</template>
