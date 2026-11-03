<script setup lang="ts">
import { computed } from "vue";
import { Badge } from "frappe-ui";
import type { DocTypeName } from "../constants";
import { statusTheme } from "../data/status";

const props = defineProps<{
	doctype: DocTypeName;
	status: string | null | undefined;
}>();

const theme = computed(() => statusTheme(props.doctype, props.status));
</script>

<template>
	<Badge v-if="status" :label="status" :theme="theme">
		<template v-if="$slots.suffix" #suffix><slot name="suffix" /></template>
	</Badge>
</template>
