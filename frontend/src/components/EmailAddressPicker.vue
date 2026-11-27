<script setup lang="ts">
import { computed, h, ref } from "vue";
import { MultiSelect } from "frappe-ui";
import UserAvatar from "./UserAvatar.vue";
import { useCachedCall } from "../data/call";
import { useDebounced } from "../data/debounce";

const props = withDefaults(
	defineProps<{
		/** The Job Applicant the email is about: the search puts them first. */
		applicant: string;
		placeholder?: string;
		disabled?: boolean;
	}>(),
	{ placeholder: "Add an address", disabled: false }
);
const value = defineModel<string[]>({ required: true });

type Suggestion = { email: string; label: string; image: string | null };

const EMAIL = /^[^\s@<>,;]+@[^\s@<>,;]+\.[^\s@<>,;]+$/;

const query = ref("");
const search = useDebounced(() => query.value);
const opened = ref(false);
const suggestions = useCachedCall<Suggestion[]>(
	"next_hire.api.candidate.search_email_addresses",
	() => ({ name: props.applicant, txt: search.value }),
	() => opened.value
);
const loading = computed(
	() => suggestions.pending || (suggestions.fetching && Boolean(search.value))
);

const labels = new Map<string, string>();
const images = new Map<string, string | null>();
function avatar(email: string) {
	return () =>
		h(UserAvatar, {
			label: labels.get(email) ?? email,
			image: images.get(email) ?? undefined,
			seed: email,
			size: "sm",
		});
}

function option(email: string) {
	const label = labels.get(email) ?? email;
	return {
		label: email,
		value: email,
		description: label !== email ? label : undefined,
		slots: { prefix: avatar(email) },
	};
}
const options = computed(() => {
	const rows = (suggestions.data ?? []).map((row) => {
		labels.set(row.email, row.label);
		images.set(row.email, row.image);
		return option(row.email);
	});
	const typed = query.value.trim().toLowerCase();
	const own =
		EMAIL.test(typed) && !rows.some((row) => row.value === typed) ? [option(typed)] : [];
	const missing = value.value
		.filter((email) => !rows.some((row) => row.value === email) && email !== typed)
		.map(option);
	return [...own, ...missing, ...rows];
});

const model = computed({
	get: () => value.value,
	set: (next: Array<string | number>) => (value.value = next.map(String)),
});
function remove(email: string) {
	value.value = value.value.filter((item) => item !== email);
}
function chipLabel(email: string): string {
	return labels.get(email) ?? email;
}

const SHOWN = 3;
const expanded = ref(false);
function onOpen(open: boolean) {
	if (open) opened.value = true;
	expanded.value = open;
}
const shown = computed(() =>
	expanded.value || value.value.length <= SHOWN ? value.value : value.value.slice(0, SHOWN)
);
const hidden = computed(() => value.value.length - shown.value.length);
</script>

<template>
	<MultiSelect
		v-model="model"
		v-model:query="query"
		:options="options"
		:filterable="false"
		:loading="loading"
		:disabled="disabled"
		:placeholder="placeholder"
		empty-text="Type a full address to add it"
		class="w-full min-w-0"
		@update:open="onOpen"
	>
		<template #trigger>
			<div
				class="flex min-h-7 w-full cursor-pointer flex-wrap items-center gap-1.5 rounded px-1 py-0.5 text-base"
				:class="disabled ? 'cursor-not-allowed opacity-60' : ''"
			>
				<span
					v-for="email in shown"
					:key="email"
					class="flex min-w-0 items-center gap-1 rounded-full bg-surface-gray-2 py-0.5 pe-1 ps-0.5 text-sm text-ink-gray-8"
				>
					<UserAvatar
						:label="chipLabel(email)"
						:image="images.get(email) ?? undefined"
						:seed="email"
						size="xs"
					/>
					<span class="max-w-56 truncate">{{ chipLabel(email) }}</span>
					<span
						role="button"
						tabindex="0"
						class="rounded-full p-0.5 text-ink-gray-5 hover:text-ink-gray-8"
						:aria-label="`Remove ${chipLabel(email)}`"
						@click.stop="remove(email)"
						@keydown.enter.stop="remove(email)"
					>
						<span class="lucide-x size-3" aria-hidden="true" />
					</span>
				</span>
				<button
					v-if="hidden"
					type="button"
					class="text-sm text-ink-gray-6 hover:text-ink-gray-8"
					@click.stop="expanded = true"
				>
					+{{ hidden }} more
				</button>
				<span v-if="!value.length" class="text-ink-gray-6">{{ placeholder }}</span>
			</div>
		</template>
	</MultiSelect>
</template>
