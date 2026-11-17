<script setup lang="ts">
import { ref } from "vue";
import { Button, Tooltip } from "frappe-ui";
import { showError } from "../data/notify";

const props = defineProps<{ refresh: () => Promise<unknown> }>();

const loading = ref(false);
async function run() {
	if (loading.value) return;
	loading.value = true;
	try {
		await props.refresh();
	} catch (error) {
		showError(error, "Could not refresh");
	} finally {
		loading.value = false;
	}
}
</script>

<template>
	<Tooltip text="Refresh">
		<Button icon="lucide-refresh-ccw" aria-label="Refresh" :loading="loading" @click="run" />
	</Tooltip>
</template>
