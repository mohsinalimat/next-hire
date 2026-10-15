<script setup lang="ts">
import { computed, ref } from "vue";
import { Button, Spinner } from "frappe-ui";
import { useHomeCall, type InterviewDays } from "../utils/api";
import { isoDate } from "../../../data/format";

const WEEKDAYS = ["M", "T", "W", "T", "F", "S", "S"];

/** The selected day, YYYY-MM-DD. Clicking a day selects it. */
const selected = defineModel<string>({ required: true });

// Months from the current month. The arrows move it.
const offset = ref(0);
const month = computed(() => {
	const now = new Date();
	return new Date(now.getFullYear(), now.getMonth() + offset.value, 1);
});

// A Monday-first grid of whole weeks around the month.
const cells = computed(() => {
	const first = month.value;
	const lead = (first.getDay() + 6) % 7;
	const daysInMonth = new Date(first.getFullYear(), first.getMonth() + 1, 0).getDate();
	const count = Math.ceil((lead + daysInMonth) / 7) * 7;
	return Array.from({ length: count }, (_, index) => {
		const date = new Date(first.getFullYear(), first.getMonth(), 1 - lead + index);
		return { date, iso: isoDate(date), muted: date.getMonth() !== first.getMonth() };
	});
});

const days = useHomeCall<InterviewDays>("get_interview_days", () => ({
	from_date: cells.value[0].iso,
	to_date: cells.value[cells.value.length - 1].iso,
}));

const today = isoDate(new Date());

// Today stays red, the board's mark. Another selected day is solid gray.
function dayTheme(iso: string): "red" | "gray" {
	return iso === today ? "red" : "gray";
}

function dayVariant(iso: string): "solid" | "ghost" {
	return iso === today || iso === selected.value ? "solid" : "ghost";
}
const label = computed(() =>
	month.value.toLocaleDateString(undefined, { month: "short", year: "numeric" })
);

function cellLabel(cell: { date: Date; iso: string }): string {
	const count = days.data?.days[cell.iso] ?? 0;
	const date = cell.date.toLocaleDateString(undefined, { dateStyle: "long" });
	return count ? `${date}, ${count} interview${count === 1 ? "" : "s"}` : date;
}
</script>

<template>
	<div class="flex flex-col gap-1.5">
		<div class="flex items-center justify-between">
			<Button variant="ghost" aria-label="Previous month" @click="offset--">
				<span class="lucide-chevron-left size-4" aria-hidden="true" />
			</Button>
			<span class="flex items-center gap-1.5 text-base font-medium text-ink-gray-9">
				{{ label }}
				<Spinner
					v-if="days.fetching"
					class="size-3.5 text-ink-gray-5"
					aria-label="Loading"
				/>
			</span>
			<Button variant="ghost" aria-label="Next month" @click="offset++">
				<span class="lucide-chevron-right size-4" aria-hidden="true" />
			</Button>
		</div>
		<div
			class="grid grid-cols-7 pb-1 pt-2 text-center text-xs text-ink-gray-5"
			aria-hidden="true"
		>
			<span v-for="(weekday, index) in WEEKDAYS" :key="index">{{ weekday }}</span>
		</div>
		<div
			class="grid grid-cols-7 justify-items-center gap-y-2.5"
			:class="days.refreshing ? 'opacity-60' : ''"
		>
			<span v-for="cell in cells" :key="cell.iso" class="relative">
				<Button
					:theme="dayTheme(cell.iso)"
					:variant="dayVariant(cell.iso)"
					class="size-7 !px-0 tabular-nums"
					:class="
						cell.muted && dayVariant(cell.iso) === 'ghost' ? '!text-ink-gray-4' : ''
					"
					:aria-label="cellLabel(cell)"
					:aria-pressed="cell.iso === selected"
					@click="selected = cell.iso"
				>
					{{ cell.date.getDate() }}
				</Button>
				<span
					v-if="days.data?.days[cell.iso] && dayVariant(cell.iso) === 'ghost'"
					class="pointer-events-none absolute -bottom-1 left-1/2 size-1 -translate-x-1/2 rounded-full bg-surface-gray-7"
					aria-hidden="true"
				/>
			</span>
		</div>
	</div>
</template>
