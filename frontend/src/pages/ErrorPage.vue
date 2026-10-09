<script setup lang="ts">
import { computed } from "vue";
import { Button } from "frappe-ui";
import PageMessage from "../components/PageMessage.vue";

const props = defineProps<{ error: unknown }>();

// Show the technical message on the dev server only.
const detail = computed(() =>
	import.meta.env.DEV && props.error instanceof Error ? props.error.message : ""
);

function reload() {
	window.location.reload();
}
</script>

<template>
	<PageMessage
		icon="lucide-triangle-alert"
		title="Something went wrong"
		description="Reload the page to try again. If it keeps happening, tell your administrator."
	>
		<p v-if="detail" class="max-w-md font-mono text-xs text-ink-gray-5">{{ detail }}</p>
		<Button label="Reload" icon-left="lucide-rotate-cw" @click="reload" />
	</PageMessage>
</template>
