<script setup lang="ts">
import { Badge } from "frappe-ui";
import { STAGE_THEMES, type StageKind } from "../../data/status";

// A candidate's stage, colored by what it is in the job's pipeline (`STAGE_THEMES`):
// the first stage gray, other steps blue, interview stages violet.
defineProps<{ stage: string; kind?: StageKind | null }>();
</script>

<template>
	<Badge
		:theme="kind ? STAGE_THEMES[kind] : 'gray'"
		class="max-w-full"
		:title="`Stage: ${stage}`"
	>
		<span class="truncate">{{ stage }}</span>
	</Badge>
</template>
