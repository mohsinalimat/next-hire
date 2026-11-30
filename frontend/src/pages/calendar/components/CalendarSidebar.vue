<script setup lang="ts">
import { Button } from "frappe-ui";
import { computed, ref } from "vue";
import MiniCalendar from "../../../components/MiniCalendar.vue";
import SkeletonList from "../../../components/skeleton/SkeletonList.vue";
import { weekdayDate, timeLabel } from "../../../data/format";
import { typeColor } from "../../../data/typeColors";
import type { Action } from "../utils/api";

const props = defineProps<{
	/** The interview rounds on the days shown (the stage each interview belongs to), with their count. */
	types: { type: string; count: number }[];
	actions: Action[] | null;
	actionsLoading: boolean;
	/** In the toolbar's Filters popover (below lg) instead of the left column. */
	floating?: boolean;
}>();
const emit = defineEmits<{ openAction: [action: Action] }>();

const day = defineModel<string>("day", { required: true });
const hidden = defineModel<string[]>("hidden", { required: true });

function toggle(type: string) {
	hidden.value = hidden.value.includes(type)
		? hidden.value.filter((name) => name !== type)
		: [...hidden.value, type];
}

/** Needs your action shows this many; Show all opens the rest. */
const ACTIONS_SHOWN = 5;
const showAllActions = ref(false);
const shownActions = computed(() =>
	showAllActions.value ? props.actions ?? [] : (props.actions ?? []).slice(0, ACTIONS_SHOWN)
);

function actionTitle(action: Action): string {
	if (action.kind === "feedback") return `Feedback due · ${action.applicant_name}`;
	const [first, ...rest] = action.people.map((person) => person.full_name);
	const who = rest.length ? `${first} +${rest.length}` : first;
	return `${who} has not accepted`;
}

function actionSub(action: Action): string {
	const when = action.from_time
		? `${weekdayDate(action.date)}, ${timeLabel(action.from_time)}`
		: weekdayDate(action.date);
	return [action.interview_type, when].filter(Boolean).join(" · ");
}
</script>

<template>
	<aside
		class="flex w-64 shrink-0 flex-col gap-5 overflow-y-auto p-4"
		:class="floating ? 'max-h-[70vh]' : 'border-e border-outline-gray-2 max-lg:hidden'"
		aria-label="Calendar filters"
	>
		<MiniCalendar v-model="day" />

		<div v-if="types.length" class="flex flex-col gap-0.5">
			<span class="px-1 pb-1 text-sm font-medium text-ink-gray-6">Interviews</span>
			<button
				v-for="item in types"
				:key="item.type"
				type="button"
				role="checkbox"
				:aria-checked="!hidden.includes(item.type)"
				class="flex items-center gap-2 rounded-3 px-1 py-1 text-left hover:bg-surface-gray-2"
				@click="toggle(item.type)"
			>
				<span
					class="flex size-4 shrink-0 items-center justify-center rounded-1"
					:class="
						hidden.includes(item.type)
							? 'border border-outline-gray-4'
							: typeColor(item.type).box
					"
					aria-hidden="true"
				>
					<span v-if="!hidden.includes(item.type)" class="lucide-check size-3" />
				</span>
				<span
					class="min-w-0 flex-1 truncate text-base text-ink-gray-8"
					:title="item.type"
					>{{ item.type }}</span
				>
				<span class="text-sm tabular-nums text-ink-gray-5">{{ item.count }}</span>
			</button>
		</div>

		<div class="flex flex-col gap-0.5">
			<span class="px-1 pb-1 text-sm font-medium text-ink-gray-6">Needs your action</span>
			<SkeletonList v-if="actionsLoading" :rows="2" />
			<span v-else-if="!actions?.length" class="px-1 text-sm text-ink-gray-5">
				Nothing waits on you
			</span>
			<button
				v-for="action in shownActions"
				v-else
				:key="`${action.kind}:${action.name}`"
				type="button"
				class="flex items-start gap-2 rounded-3 px-1 py-1.5 text-left hover:bg-surface-gray-2"
				@click="emit('openAction', action)"
			>
				<span
					class="mt-0.5 size-4 shrink-0"
					:class="
						action.kind === 'feedback'
							? 'lucide-file-text text-ink-red-7'
							: 'lucide-clock text-ink-amber-8'
					"
					aria-hidden="true"
				/>
				<span class="flex min-w-0 flex-col gap-0.5">
					<span class="break-words text-base text-ink-gray-8">{{
						actionTitle(action)
					}}</span>
					<span class="break-words text-sm text-ink-gray-5">{{
						actionSub(action)
					}}</span>
				</span>
			</button>
			<Button
				v-if="!actionsLoading && (actions?.length ?? 0) > ACTIONS_SHOWN"
				class="self-start"
				variant="ghost"
				size="sm"
				:label="showAllActions ? 'Show less' : `Show all (${actions?.length})`"
				@click="showAllActions = !showAllActions"
			/>
		</div>
	</aside>
</template>
