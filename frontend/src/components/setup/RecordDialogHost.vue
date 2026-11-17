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

function changed(name?: string) {
	openedRecord.value?.onChanged?.(name);
}
</script>

<template>
	<RecordDialog
		v-if="openedRecord"
		:key="`${openedRecord.doctype}:${openedRecord.name ?? 'new'}`"
		v-model:open="open"
		:doctype="openedRecord.doctype"
		:label="openedRecord.label"
		:name="openedRecord.name"
		:description="openedRecord.description"
		:defaults="openedRecord.defaults"
		:title-field="openedRecord.titleField"
		@changed="changed"
		@deleted="changed()"
	/>
</template>
