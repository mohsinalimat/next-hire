<script setup lang="ts">
import { computed } from "vue";
import { Badge } from "frappe-ui";
import { JOB_TYPES } from "../../data/status";

const props = defineProps<{ type: string }>();
const style = computed(() => JOB_TYPES[props.type]);
</script>

<template>
	<Badge :theme="style?.theme ?? 'gray'" :label="type">
		<template #prefix>
			<span :class="style?.icon ?? 'lucide-briefcase'" class="size-3" aria-hidden="true" />
		</template>
	</Badge>
</template>
