<script setup lang="ts">
import { computed } from "vue";
import { parseDate, siteToday, timeLabel } from "../../../data/format";
import { typeColor } from "../../../data/typeColors";
import { daysBetween } from "../utils/dates";
import type { CalendarEvent } from "../utils/api";

const props = defineProps<{
	/** First and last day of the grid: whole weeks around the month. */
	from: string;
	to: string;
	/** A day of the month shown, to mute the days of the months around it. */
	month: string;
	events: CalendarEvent[];
	selected: string | null;
}>();
const emit = defineEmits<{ select: [name: string]; openDay: [iso: string] }>();

const MAX_PER_DAY = 3;
const today = siteToday();

const weekdays = computed(() =>
	daysBetween(props.from, props.to)
		.slice(0, 7)
		.map((day) => parseDate(day).toLocaleDateString(undefined, { weekday: "short" }))
);

const cells = computed(() => {
	const month = parseDate(props.month).getMonth();
	const byDay = new Map<string, CalendarEvent[]>();
	for (const event of props.events) {
		byDay.set(event.date, [...(byDay.get(event.date) ?? []), event]);
	}
	return daysBetween(props.from, props.to).map((day) => {
		const date = parseDate(day);
		const events = byDay.get(day) ?? [];
		return {
			day,
			date,
			muted: date.getMonth() !== month,
			weekend: date.getDay() === 0 || date.getDay() === 6,
			shown: events.slice(0, MAX_PER_DAY),
			more: Math.max(events.length - MAX_PER_DAY, 0),
		};
	});
});
const rows = computed(() => cells.value.length / 7);
</script>

<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<div class="grid shrink-0 grid-cols-7 border-b border-outline-gray-2">
			<span
				v-for="(weekday, index) in weekdays"
				:key="index"
				class="px-2 py-2 text-sm text-ink-gray-6"
				:class="index ? 'border-s border-outline-gray-1' : ''"
			>
				{{ weekday }}
			</span>
		</div>
		<div
			class="grid min-h-0 flex-1 grid-cols-7 overflow-y-auto"
			:style="{ gridTemplateRows: `repeat(${rows}, minmax(7rem, 1fr))` }"
		>
			<div
				v-for="(cell, index) in cells"
				:key="cell.day"
				class="flex min-w-0 flex-col gap-0.5 border-b border-outline-gray-1 p-1"
				:class="[
					index % 7 ? 'border-s' : '',
					cell.muted || cell.weekend ? 'bg-surface-gray-1' : '',
				]"
			>
				<button
					type="button"
					class="flex size-6 items-center justify-center self-start rounded-full text-sm tabular-nums hover:bg-surface-gray-3"
					:class="
						cell.day === today
							? 'bg-surface-red-7 text-ink-base hover:bg-surface-red-7 dark:text-ink-red-9'
							: cell.muted
							? 'text-ink-gray-4'
							: 'text-ink-gray-8'
					"
					:aria-label="`Open ${cell.date.toLocaleDateString(undefined, {
						dateStyle: 'full',
					})}`"
					@click="emit('openDay', cell.day)"
				>
					{{ cell.date.getDate() }}
				</button>
				<button
					v-for="event in cell.shown"
					:key="event.name"
					type="button"
					class="flex min-w-0 items-center gap-1.5 rounded-2 px-1.5 py-0.5 text-left text-xs"
					:class="[
						typeColor(event.round).tint,
						event.name === selected ? 'ring-2 ring-inset ring-outline-gray-5' : '',
					]"
					@click="emit('select', event.name)"
				>
					<span v-if="event.from_time" class="shrink-0 tabular-nums opacity-80">
						{{ timeLabel(event.from_time) }}
					</span>
					<span class="truncate font-medium">{{ event.applicant_name }}</span>
				</button>
				<button
					v-if="cell.more"
					type="button"
					class="self-start rounded-2 px-1.5 text-xs text-ink-gray-6 hover:bg-surface-gray-3"
					@click="emit('openDay', cell.day)"
				>
					+{{ cell.more }} more
				</button>
			</div>
		</div>
	</div>
</template>
