<script setup lang="ts">
import { computed } from "vue";
import { Button, Checkbox, Popover } from "frappe-ui";
import UserAvatar from "../../../components/UserAvatar.vue";
import type { Person } from "../../../data/people";

export type Who = "all" | "mine";

const props = defineProps<{
	/** Interviewers on the panels of the loaded range, with their interview count. */
	options: (Person & { count: number })[];
	counts: { all: number; mine: number };
}>();
const who = defineModel<Who>("who", { required: true });
const people = defineModel<string[]>("people", { required: true });

const scopes = computed(() => [
	{
		value: "all" as const,
		label: "All interviews",
		sub: "Everyone on the hiring team",
		count: props.counts.all,
	},
	{
		value: "mine" as const,
		label: "My interviews",
		sub: "Where you are on the panel",
		count: props.counts.mine,
	},
]);

const label = computed(() => {
	if (people.value.length === 1) {
		return (
			props.options.find((option) => option.user === people.value[0])?.full_name ??
			"1 person"
		);
	}
	if (people.value.length) return `${people.value.length} people`;
	return who.value === "mine" ? "My interviews" : "All interviews";
});
const filtered = computed(() => who.value !== "all" || people.value.length > 0);

const note = computed(() => {
	if (people.value.length) return "Interviews where any picked person is on the panel";
	if (who.value === "mine") return "Interviews without you are hidden";
	return "Pick people to see only their interviews";
});

function pickScope(value: Who) {
	who.value = value;
	people.value = [];
}

function togglePerson(user: string, on: boolean) {
	people.value = on ? [...people.value, user] : people.value.filter((name) => name !== user);
}

function reset() {
	who.value = "all";
	people.value = [];
}
</script>

<template>
	<Popover align="end">
		<template #trigger>
			<Button icon-left="lucide-users" :label="label" variant="subtle">
				<template #suffix>
					<span class="lucide-chevron-down size-4 text-ink-gray-5" aria-hidden="true" />
				</template>
			</Button>
		</template>
		<template #default>
			<div
				class="flex w-72 flex-col gap-0.5 p-1.5"
				role="group"
				aria-label="Whose interviews"
			>
				<button
					v-for="scope in scopes"
					:key="scope.value"
					type="button"
					role="radio"
					:aria-checked="!people.length && who === scope.value"
					class="flex items-center gap-2.5 rounded-3 px-2 py-1.5 text-left hover:bg-surface-gray-2"
					@click="pickScope(scope.value)"
				>
					<span
						class="size-4 shrink-0 rounded-full"
						:class="
							!people.length && who === scope.value
								? 'border-4 border-outline-gray-9'
								: 'border border-outline-gray-4'
						"
						aria-hidden="true"
					/>
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="text-base text-ink-gray-8">{{ scope.label }}</span>
						<span class="text-sm text-ink-gray-5">{{ scope.sub }}</span>
					</span>
					<span class="text-sm tabular-nums text-ink-gray-5">{{ scope.count }}</span>
				</button>

				<template v-if="options.length">
					<div class="my-1 border-t border-outline-gray-1" />
					<span class="px-2 py-1 text-sm text-ink-gray-5">Interviewers</span>
					<div class="flex max-h-64 flex-col gap-0.5 overflow-y-auto">
						<label
							v-for="option in options"
							:key="option.user"
							class="flex cursor-pointer items-center gap-2.5 rounded-3 px-2 py-1.5 hover:bg-surface-gray-2"
						>
							<Checkbox
								:model-value="people.includes(option.user)"
								@update:model-value="togglePerson(option.user, Boolean($event))"
							/>
							<UserAvatar
								:label="option.full_name"
								:image="option.image ?? undefined"
								size="sm"
							/>
							<span class="flex min-w-0 flex-1 flex-col">
								<span class="truncate text-base text-ink-gray-8">{{
									option.full_name
								}}</span>
								<span
									v-if="option.designation"
									class="truncate text-sm text-ink-gray-5"
									>{{ option.designation }}</span
								>
							</span>
							<span class="text-sm tabular-nums text-ink-gray-5">{{
								option.count
							}}</span>
						</label>
					</div>
				</template>

				<div
					class="mt-1 flex items-center justify-between gap-2 border-t border-outline-gray-1 px-2 pt-2"
				>
					<span class="text-sm text-ink-gray-5">{{ note }}</span>
					<Button
						v-if="filtered"
						size="sm"
						variant="ghost"
						label="Reset"
						@click="reset"
					/>
				</div>
			</div>
		</template>
	</Popover>
</template>
