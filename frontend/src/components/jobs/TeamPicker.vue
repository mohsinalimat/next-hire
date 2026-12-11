<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Button, TextInput, Tooltip } from "frappe-ui";
import LinkCombobox from "../LinkCombobox.vue";
import UserAvatar from "../UserAvatar.vue";
import { LinkDocType } from "../../constants";
import { showError } from "../../data/notify";
import { peopleByEmail } from "../../data/people";
import type { TeamPerson } from "../../data/jobForm";

// A stage's Team: the people as chips with their avatar, picked from the users or typed
// as any email address. Saved as before, addresses separated by commas. An address that
// is no user or employee shows a gray avatar.
const props = defineProps<{ disabled?: boolean; label?: string }>();
const team = defineModel<string | null>({ required: true });

const emails = computed(() => [
	...new Set(
		(team.value ?? "")
			.split(/[,;\n]/)
			.map((email) => email.trim().toLowerCase())
			.filter(Boolean)
	),
]);
function save(next: string[]) {
	team.value = next.length ? next.join(", ") : null;
}

// Who each address is, looked up once per address.
const people = ref<Record<string, TeamPerson>>({});
const looked = new Set<string>();
watch(
	emails,
	async (list) => {
		const missing = list.filter((email) => !looked.has(email));
		if (!missing.length) return;
		missing.forEach((email) => looked.add(email));
		people.value = { ...people.value, ...(await peopleByEmail(missing)) };
	},
	{ immediate: true }
);
function nameOf(email: string): string {
	return people.value[email]?.name ?? email;
}

// Add a user from the search, or a typed address on Enter.
const picked = ref<string | null>(null);
watch(picked, (user) => {
	if (!user) return;
	add(user);
	picked.value = null;
});
const typed = ref("");
const EMAIL = /^[^\s@,;]+@[^\s@,;]+\.[^\s@,;]+$/;
function addTyped() {
	const email = typed.value.trim().toLowerCase();
	if (!email) return;
	if (!EMAIL.test(email)) {
		showError(`${email} is not an email address.`, "Could not add to the team");
		return;
	}
	add(email);
	typed.value = "";
}
function add(email: string) {
	const address = email.trim().toLowerCase();
	if (!emails.value.includes(address)) save([...emails.value, address]);
}
function remove(email: string) {
	save(emails.value.filter((item) => item !== email));
}
</script>

<template>
	<div class="flex min-w-0 flex-col gap-2">
		<div v-if="emails.length" class="flex flex-wrap gap-1.5">
			<Tooltip
				v-for="email in emails"
				:key="email"
				:text="people[email] ? email : `${email} · Not a user or employee`"
			>
				<span
					class="flex max-w-full items-center gap-1.5 rounded-full bg-surface-gray-2 py-0.5 pe-1 ps-0.5 text-sm text-ink-gray-8"
				>
					<UserAvatar
						:label="nameOf(email)"
						:seed="email"
						:image="people[email]?.image ?? undefined"
						:theme="people[email] ? undefined : 'gray'"
						size="sm"
					/>
					<span class="truncate">{{ nameOf(email) }}</span>
					<Button
						v-if="!props.disabled"
						variant="ghost"
						size="sm"
						icon="lucide-x"
						class="!size-5"
						:aria-label="`Remove ${nameOf(email)} from the team`"
						@click="remove(email)"
					/>
				</span>
			</Tooltip>
		</div>
		<div v-if="!props.disabled" class="grid grid-cols-1 gap-2 sm:grid-cols-2">
			<LinkCombobox
				:actions="false"
				v-model="picked"
				:doctype="LinkDocType.USER"
				placeholder="Add a person"
				:aria-label="`Add a person to ${props.label ?? 'the team'}`"
				hiring-first
				required
			/>
			<TextInput
				v-model="typed"
				type="email"
				placeholder="Or type an email, then Enter"
				:aria-label="`Add an email address to ${props.label ?? 'the team'}`"
				@keydown.enter.prevent="addTyped"
				@blur="typed.trim() && addTyped()"
			/>
		</div>
		<span v-else-if="!emails.length" class="text-sm text-ink-gray-6">No team</span>
	</div>
</template>
