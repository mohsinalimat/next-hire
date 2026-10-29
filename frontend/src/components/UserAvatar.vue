<script setup lang="ts">
import { computed } from "vue";
import { Avatar } from "frappe-ui";
import { avatarTheme, type AvatarTheme } from "../data/avatarTheme";

const props = defineProps<{
	label?: string | null;
	/** What picks the color, when the label is not the person: an email or a user id. */
	seed?: string | null;
	/** A fixed color, for example gray for someone who has not answered. */
	theme?: AvatarTheme;
}>();

const color = computed(() => props.theme ?? avatarTheme(props.seed ?? props.label));
</script>

<template>
	<Avatar :label="label ?? undefined" :theme="color">
		<template v-if="$slots.default" #default><slot /></template>
		<template v-if="$slots.indicator" #indicator><slot name="indicator" /></template>
	</Avatar>
</template>
