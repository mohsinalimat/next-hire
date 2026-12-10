<script setup lang="ts">
import { computed } from "vue";
import { RouterLink, type RouteLocationRaw } from "vue-router";
import { NumberCard } from "frappe-ui/charts";
import type { Summary } from "../utils/api";
import { appliedRoute } from "../../../data/candidates";
import { isoDate, parseDate, plural, siteToday } from "../../../data/format";
import { OPEN_JOBS_ROUTE } from "../../../data/jobs";

const props = defineProps<{
	summary: Summary | null;
	loading: boolean;
	error?: string | null;
}>();

const PLACEHOLDERS: Tile[] = [
	["open_jobs", "Open roles"],
	["new_applicants", "New applicants"],
	["interviews", "Interviews this week"],
	["offers", "Offers out"],
	["hires", "Joined"],
].map(([key, label]) => ({ key, label, value: 0, caption: "" }));

type Tile = {
	key: string;
	label: string;
	value: number;
	/** Change since the previous period, shown with an arrow. */
	change?: number;
	caption: string;
	/** The caption when the change is 0. */
	zeroCaption?: string;
	/** The list behind the number, with its filters. */
	to?: RouteLocationRaw;
};

/** The last 7 days, today included, as the server counts New applicants. */
function lastWeek() {
	const today = parseDate(siteToday());
	const from = new Date(today);
	from.setDate(today.getDate() - 6);
	return appliedRoute(isoDate(from), isoDate(today));
}

const tiles = computed<Tile[]>(() => {
	const s = props.summary;
	if (!s) return PLACEHOLDERS;
	const tiles: Tile[] = [];
	if (s.open_jobs)
		tiles.push({
			key: "open_jobs",
			label: "Open roles",
			value: s.open_jobs.jobs,
			caption: plural(s.open_jobs.openings, "opening"),
			to: OPEN_JOBS_ROUTE,
		});
	if (s.new_applicants)
		tiles.push({
			key: "new_applicants",
			label: "New applicants",
			value: s.new_applicants.value,
			change: s.new_applicants.value - s.new_applicants.previous,
			caption: "since last week",
			to: lastWeek(),
		});
	if (s.interviews_this_week)
		tiles.push({
			key: "interviews",
			label: "Interviews this week",
			value: s.interviews_this_week.value,
			change: s.interviews_this_week.value - s.interviews_this_week.previous,
			caption: "since last week",
		});
	if (s.offers_out)
		tiles.push({
			key: "offers",
			label: "Offers out",
			value: s.offers_out.value,
			change: s.offers_out.sent,
			caption: "sent this week",
			zeroCaption: "None sent this week",
		});
	if (s.hires)
		tiles.push({
			key: "hires",
			label: "Joined",
			value: s.hires.value,
			change: s.hires.value - s.hires.previous,
			caption: "vs last 30 days",
		});
	return tiles;
});
</script>

<template>
	<div
		class="mt-2 grid grid-cols-[repeat(auto-fit,minmax(10.5rem,1fr))] gap-4 max-sm:grid-cols-2 max-sm:gap-2 max-sm:[&>:last-child:nth-child(odd)]:col-span-2"
		:aria-busy="loading"
	>
		<component
			:is="tile.to ? RouterLink : 'div'"
			v-for="tile in tiles"
			:key="tile.key"
			:to="tile.to"
			class="group rounded-4 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-outline-gray-3"
		>
			<NumberCard
				class="h-full"
				:class="tile.to ? 'transition-colors group-hover:bg-surface-gray-1' : ''"
				:title="tile.label"
				:value="tile.value"
				:delta="tile.change || null"
				:delta-caption="
					tile.change === 0
						? tile.zeroCaption ?? `No change ${tile.caption}`
						: tile.caption
				"
				:loading="!summary && loading"
				:error="summary ? null : error"
			/>
		</component>
	</div>
</template>
