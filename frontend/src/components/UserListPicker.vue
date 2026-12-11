<script setup lang="ts">
import { reactive, ref, watch } from "vue";
import { Button } from "frappe-ui";
import LinkCombobox from "./LinkCombobox.vue";
import UserAvatar from "./UserAvatar.vue";
import { LinkDocType } from "../constants";
import { personOf, type Person } from "../data/people";

const props = withDefaults(
	defineProps<{
		known?: Record<string, Person>;
		/** Only users with this role can be added. */
		userRole?: string | null;
		placeholder?: string;
		disabled?: boolean;
	}>(),
	{ known: () => ({}), userRole: null, placeholder: "Add a person", disabled: false }
);
const users = defineModel<string[]>({ required: true });

const people = reactive<Record<string, Person>>({});
watch(
	() => [users.value, props.known] as const,
	async ([list, known]) => {
		Object.assign(people, known);
		for (const user of list) if (!people[user]) people[user] = await personOf(user);
	},
	{ immediate: true, deep: true }
);

const picked = ref<string | null>(null);
watch(picked, (user) => {
	if (!user) return;
	if (!users.value.includes(user)) users.value = [...users.value, user];
	picked.value = null;
});
function remove(user: string) {
	users.value = users.value.filter((item) => item !== user);
}
</script>

<template>
	<div class="flex min-w-0 flex-col gap-2">
		<div v-if="users.length" class="flex flex-wrap gap-1.5">
			<span
				v-for="user in users"
				:key="user"
				class="flex max-w-full items-center gap-1.5 rounded-full bg-surface-gray-2 py-0.5 pe-1 ps-0.5 text-sm text-ink-gray-8"
			>
				<UserAvatar
					:label="people[user]?.full_name ?? user"
					:seed="user"
					:image="people[user]?.image ?? undefined"
					size="sm"
				/>
				<span class="truncate">{{ people[user]?.full_name ?? user }}</span>
				<Button
					v-if="!disabled"
					variant="ghost"
					size="sm"
					icon="lucide-x"
					class="!size-5"
					:aria-label="`Remove ${people[user]?.full_name ?? user}`"
					@click="remove(user)"
				/>
			</span>
		</div>
		<LinkCombobox
			v-if="!disabled"
			v-model="picked"
			:actions="false"
			:doctype="LinkDocType.USER"
			:user-role="userRole"
			:placeholder="placeholder"
			required
		/>
		<span v-else-if="!users.length" class="text-sm text-ink-gray-6">Not set</span>
	</div>
</template>
