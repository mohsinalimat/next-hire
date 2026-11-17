<script setup lang="ts">
import { Badge } from "frappe-ui";
import type { Verdict } from "../../../../constants";
import { VERDICT_THEMES } from "../../utils/evaluation";

defineProps<{ verdict: Verdict }>();
</script>

<template>
	<Badge :theme="VERDICT_THEMES[verdict]" :label="verdict" />
</template>
