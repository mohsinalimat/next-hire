<script setup lang="ts">
import { computed } from "vue";
import { MEETING_TYPES, type MeetingType } from "../utils/api";

/** A meeting type's logo (Google Meet, Zoom), or its icon (Other link). */
const props = defineProps<{ type: MeetingType | string | null | undefined }>();
const current = computed(() => MEETING_TYPES.find((item) => item.value === props.type));
</script>

<template>
	<img v-if="current?.logo" :src="current.logo" alt="" class="size-4 shrink-0" />
	<span
		v-else-if="current"
		:class="current.icon"
		class="size-4 shrink-0 text-ink-gray-5"
		aria-hidden="true"
	/>
</template>
