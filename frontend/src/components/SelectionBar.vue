<script setup lang="ts">
import { Button, Checkbox, Dropdown } from "frappe-ui";

defineProps<{
	count: number;
	/** The noun for one row, for "3 jobs selected". */
	noun: string;
	/** The bulk actions, as frappe-ui Dropdown options. */
	actions: { label: string; icon?: string; theme?: "red"; onClick: () => void }[];
	/** Every loaded row is checked, so Select all has nothing to add. */
	allSelected: boolean;
	/** An action is running: the menu button spins and the bar's buttons are off. */
	busy?: boolean;
}>();

const emit = defineEmits<{ selectAll: []; clear: [] }>();
</script>

<template>
	<Transition
		enter-active-class="duration-300 ease-out"
		enter-from-class="opacity-0"
		leave-active-class="duration-300 ease-in"
		leave-to-class="opacity-0"
	>
		<div
			v-if="count"
			class="absolute inset-x-0 bottom-6 z-20 mx-auto w-[min(45rem,calc(100%-2rem))] text-base"
			role="toolbar"
			:aria-label="`${count} ${noun}${count === 1 ? '' : 's'} selected`"
		>
			<div
				class="flex w-full items-center gap-4 rounded-4 bg-surface-base px-5 py-3 shadow-2xl"
			>
				<div
					class="flex flex-1 items-center justify-between gap-3 border-r border-outline-gray-2 pr-1 text-ink-gray-9"
				>
					<span class="flex items-center gap-3">
						<Checkbox :model-value="true" disabled aria-hidden="true" />
						{{ count }} {{ noun }}{{ count === 1 ? "" : "s" }} selected
					</span>
					<Dropdown :options="actions" align="end" class="me-3">
						<Button
							variant="ghost"
							icon="lucide-ellipsis"
							aria-label="Bulk actions"
							:loading="busy"
						/>
					</Dropdown>
				</div>
				<div class="flex items-center gap-1">
					<Button
						variant="ghost"
						label="Select all"
						class="text-ink-gray-7"
						:disabled="allSelected || busy"
						@click="emit('selectAll')"
					/>
					<Button
						variant="ghost"
						icon="lucide-x"
						aria-label="Clear selection"
						:disabled="busy"
						@click="emit('clear')"
					/>
				</div>
			</div>
		</div>
	</Transition>
</template>
