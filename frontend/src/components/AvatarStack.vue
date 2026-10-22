<script setup lang="ts">
import { computed } from "vue";
import { Avatar, Tooltip } from "frappe-ui";

const props = withDefaults(
	defineProps<{
		/** `accepted` adds a green check: the person accepted the calendar invite. */
		people: { key: string; name: string; image?: string | null; accepted?: boolean }[];
		/** How many people show before the "+N" bubble. */
		max?: number;
		/** The total, when there are more people than `people` holds. */
		total?: number;
		size?: "sm" | "md";
	}>(),
	{ max: 3, total: undefined, size: "sm" }
);

const shown = computed(() => props.people.slice(0, props.max));
const more = computed(() => (props.total ?? props.people.length) - shown.value.length);
</script>

<template>
	<span class="isolate flex shrink-0">
		<Tooltip
			v-for="(person, index) in shown"
			:key="person.key"
			:text="person.accepted ? `${person.name} · accepted` : person.name"
		>
			<span
				class="relative flex shrink-0 cursor-pointer rounded-full transition-transform duration-150 ease-out hover:z-10 hover:-translate-y-0.5 hover:scale-110 motion-reduce:transition-none motion-reduce:hover:transform-none"
				:class="index ? '-ml-2' : ''"
			>
				<Avatar
					:label="person.name"
					:image="person.image ?? undefined"
					:size="size"
					class="ring-2 ring-[var(--nh-card-bg,var(--surface-base))]"
				/>
				<span
					v-if="person.accepted"
					class="absolute -bottom-0.5 -right-0.5 flex size-3 items-center justify-center rounded-full bg-surface-green-7 text-white ring-2 ring-[var(--nh-card-bg,var(--surface-base))]"
				>
					<span class="lucide-check size-2" aria-hidden="true" />
					<span class="sr-only">Accepted the invite</span>
				</span>
			</span>
		</Tooltip>
		<span
			v-if="more > 0"
			class="relative -ml-2 flex items-center justify-center rounded-full bg-surface-gray-3 text-2xs font-semibold text-ink-gray-7 ring-2 ring-[var(--nh-card-bg,var(--surface-base))]"
			:class="size === 'md' ? 'size-6' : 'size-5'"
		>
			+{{ more }}
		</span>
	</span>
</template>
