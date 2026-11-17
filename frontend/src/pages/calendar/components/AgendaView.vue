<script setup lang="ts">
import { computed } from "vue";
import { parseDate, siteToday, timeRange } from "../../../data/format";
import { typeColor } from "../../../data/typeColors";
import type { CalendarEvent } from "../utils/api";

const props = defineProps<{ events: CalendarEvent[]; selected: string | null }>();
const emit = defineEmits<{ select: [name: string] }>();

const today = siteToday();

/** "Today · Thu, Oct" or "Mon, Sep": the big number above it is the day. */
function dayLabel(day: string, date: Date): string {
	const weekday = date.toLocaleDateString(undefined, { weekday: "short" });
	const month = date.toLocaleDateString(undefined, { month: "short" });
	return `${day === today ? "Today · " : ""}${weekday}, ${month}`;
}

// One group per day that has interviews, in date order (the server sends them sorted).
const groups = computed(() => {
	const map = new Map<string, CalendarEvent[]>();
	for (const event of props.events) map.set(event.date, [...(map.get(event.date) ?? []), event]);
	return [...map].map(([day, events]) => ({ day, date: parseDate(day), events }));
});
</script>

<template>
	<div class="min-h-0 flex-1 overflow-y-auto">
		<div
			v-for="group in groups"
			:key="group.day"
			class="flex gap-4 border-b border-outline-gray-1 px-4 py-3"
		>
			<span class="flex w-24 shrink-0 flex-col">
				<span
					class="text-xl font-semibold tabular-nums"
					:class="group.day === today ? 'text-ink-red-7' : 'text-ink-gray-9'"
				>
					{{ group.date.getDate() }}
				</span>
				<span class="text-sm text-ink-gray-6">
					{{ dayLabel(group.day, group.date) }}
				</span>
			</span>
			<span class="flex min-w-0 flex-1 flex-col gap-1">
				<button
					v-for="event in group.events"
					:key="event.name"
					type="button"
					class="flex items-center gap-3 rounded-4 px-2 py-1.5 text-left hover:bg-surface-gray-2"
					:class="event.name === selected ? 'bg-surface-gray-2' : ''"
					@click="emit('select', event.name)"
				>
					<span class="w-36 shrink-0 text-sm tabular-nums text-ink-gray-7">
						{{
							event.from_time ? timeRange(event.from_time, event.to_time) : "No time"
						}}
					</span>
					<span
						class="w-0.5 shrink-0 self-stretch rounded-full"
						:class="typeColor(event.round).bar"
					/>
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="truncate text-base font-medium text-ink-gray-9">{{
							event.applicant_name
						}}</span>
						<span class="truncate text-sm text-ink-gray-6">
							{{ [event.stage, event.job_title].filter(Boolean).join(" · ") }}
						</span>
					</span>
					<span
						v-if="event.round"
						class="max-w-56 shrink-0 truncate rounded-2 px-1.5 py-0.5 text-xs max-md:hidden"
						:class="typeColor(event.round).tint"
					>
						{{ event.round }}
					</span>
				</button>
			</span>
		</div>
	</div>
</template>
