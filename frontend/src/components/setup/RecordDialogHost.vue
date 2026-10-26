<script setup lang="ts">
import { computed } from "vue";
import RecordDialog from "./RecordDialog.vue";
import { openedRecord } from "../../data/recordDialog";

const open = computed({
	get: () => openedRecord.value !== null,
	set: (value: boolean) => {
		if (!value) openedRecord.value = null;
	},
});

function changed() {
	openedRecord.value?.onChanged?.();
}
</script>

<template>
	<RecordDialog
		v-if="openedRecord"
		:key="`${openedRecord.doctype}:${openedRecord.name}`"
		v-model:open="open"
		:doctype="openedRecord.doctype"
		:label="openedRecord.label"
		:name="openedRecord.name"
		@changed="changed"
		@deleted="changed"
	/>
</template>
