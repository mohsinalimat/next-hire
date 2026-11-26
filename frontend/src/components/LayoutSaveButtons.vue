<script setup lang="ts">
import { Button } from "frappe-ui";
import type { ListLayout } from "../data/layouts";

defineProps<{ layout: ListLayout }>();
const emit = defineEmits<{ saveNew: [] }>();
</script>

<template>
	<template v-if="layout.dirty">
		<Button
			icon-left="lucide-undo-2"
			aria-label="Discard"
			tooltip="Discard"
			:disabled="layout.saving"
			@click="layout.apply(layout.current)"
		>
			<span class="max-sm:hidden">Discard</span>
		</Button>
		<Button
			v-if="layout.current?.editable"
			icon-left="lucide-save"
			aria-label="Save changes"
			:loading="layout.saving"
			@click="layout.saveChanges()"
		>
			<span class="max-sm:hidden">Save changes</span>
		</Button>
		<Button
			v-else
			icon-left="lucide-bookmark-plus"
			aria-label="Save as new layout"
			@click="emit('saveNew')"
		>
			<span class="max-sm:hidden">Save as new layout</span>
		</Button>
	</template>
	<Button
		v-else-if="layout.unsaved"
		icon-left="lucide-bookmark-plus"
		aria-label="Save layout"
		@click="emit('saveNew')"
	>
		<span class="max-sm:hidden">Save layout</span>
	</Button>
</template>
