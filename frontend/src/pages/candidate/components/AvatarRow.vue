<script setup lang="ts">
import { computed } from "vue";
import AvatarStack from "../../../components/AvatarStack.vue";
import type { Person } from "../../../data/people";

const props = defineProps<{ people: Person[] }>();

const stack = computed(() =>
	props.people.map((person) => ({
		key: person.user,
		name: person.full_name,
		image: person.image,
	}))
);
// "Nicol and Dimpal", or "Nicol, Dimpal and 2 others".
const names = computed(() => {
	const first = props.people.map((person) => person.full_name.split(" ")[0]);
	if (first.length <= 2) return first.join(" and ");
	return `${first.slice(0, 2).join(", ")} and ${first.length - 2} others`;
});
</script>

<template>
	<span class="flex min-w-0 items-center gap-2">
		<AvatarStack :people="stack" :max="4" />
		<span class="truncate text-sm text-ink-gray-6">{{ names }}</span>
	</span>
</template>
