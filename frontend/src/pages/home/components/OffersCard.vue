<script setup lang="ts">
import { computed } from "vue";
import { Avatar, Badge } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonList from "../../../components/skeleton/SkeletonList.vue";
import { useHomeCall, type Offers } from "../utils/api";
import { DocType } from "../../../constants";
import { deskUrl } from "../../../data/desk";
import { plural, shortDate } from "../../../data/format";

// Waiting longer than this many days shows in red.
const LATE_REPLY_DAYS = 5;

const offers = useHomeCall<Offers>("get_offers", () => ({ limit: 3 }));

function waiting(days: number | null): { label: string; theme: "gray" | "red" } {
	if (days == null) return { label: "Waiting", theme: "gray" };
	if (days > LATE_REPLY_DAYS) return { label: `No reply · ${days} days`, theme: "red" };
	return { label: days ? `Waiting ${plural(days, "day")}` : "Sent today", theme: "gray" };
}

const history = computed(() => offers.data?.history);
const hasHistory = computed(
	() =>
		history.value &&
		history.value.accepted + history.value.rejected + history.value.waiting > 0
);
</script>

<template>
	<SectionCard title="Offers in flight">
		<template v-if="offers.data?.waiting" #badge>
			<Badge theme="amber" :label="`${offers.data.waiting} waiting`" />
		</template>
		<DataState
			:loading="offers.pending"
			:refreshing="offers.refreshing"
			:error="offers.error?.message"
			:empty="!offers.data?.rows.length && !hasHistory"
			title="No offers waiting"
			description="Offers sent to candidates will show here until they reply."
		>
			<template #skeleton><SkeletonList :rows="3" lead="avatar" /></template>
			<div class="flex grow flex-col">
				<p v-if="!offers.data?.rows.length" class="py-2.5 text-sm text-ink-gray-5">
					No offer is waiting for a reply.
				</p>
				<a
					v-for="row in offers.data?.rows"
					:key="row.name"
					:href="deskUrl(DocType.JOB_OFFER, row.name)"
					target="_blank"
					rel="noopener"
					class="flex items-center gap-2.5 border-b border-outline-gray-1 py-2.5"
				>
					<Avatar :label="row.applicant_name" size="lg" theme="blue" />
					<span class="flex min-w-0 grow flex-col gap-1">
						<span class="truncate text-base font-medium text-ink-gray-9">{{
							row.applicant_name
						}}</span>
						<span class="truncate text-xs text-ink-gray-5">
							{{
								[
									row.designation,
									row.offer_date && `sent ${shortDate(row.offer_date)}`,
								]
									.filter(Boolean)
									.join(" · ")
							}}
						</span>
					</span>
					<Badge
						:theme="waiting(row.days_waiting).theme"
						:label="waiting(row.days_waiting).label"
					/>
				</a>
				<div v-if="history && hasHistory" class="mt-auto flex flex-col gap-1.5 pt-3">
					<span
						class="flex h-1.5 gap-0.5 overflow-hidden rounded-full"
						aria-hidden="true"
					>
						<span class="bg-surface-green-7" :style="{ flex: history.accepted }" />
						<span class="bg-surface-orange-6" :style="{ flex: history.rejected }" />
						<span class="bg-surface-gray-3" :style="{ flex: history.waiting }" />
					</span>
					<span class="text-xs text-ink-gray-6">
						Last {{ offers.data?.history_days }} days:
						<span class="text-ink-gray-9">{{ history.accepted }} accepted</span>
						· {{ history.rejected }} declined · {{ history.waiting }} waiting
					</span>
				</div>
			</div>
		</DataState>
	</SectionCard>
</template>
