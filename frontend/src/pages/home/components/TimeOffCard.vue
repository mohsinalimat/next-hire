<script setup lang="ts">
import { Button } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonStats from "../../../components/skeleton/SkeletonStats.vue";
import { useHomeCall, type TimeOff } from "../utils/api";
import { DocType } from "../../../constants";
import { canCreate } from "../../../data/boot";
import { deskUrl } from "../../../data/desk";

const ACCENTS = [
	"bg-surface-blue-6",
	"bg-surface-violet-6",
	"bg-surface-orange-7",
	"bg-surface-amber-6",
	"bg-surface-teal-6",
	"bg-surface-pink-6",
];

const timeOff = useHomeCall<TimeOff>("get_time_off");
const canRequest = canCreate(DocType.LEAVE_APPLICATION);

function days(value: number): string {
	return String(Math.round(value * 10) / 10);
}
</script>

<template>
	<SectionCard title="Your time-off balances">
		<DataState
			:loading="timeOff.pending"
			:refreshing="timeOff.refreshing"
			:error="timeOff.error?.message"
			:empty="!timeOff.data?.rows.length"
			title="No leave balances"
			:description="
				timeOff.data && !timeOff.data.employee
					? 'Your user is not linked to an active employee.'
					: 'Your leave balances will show here when HR allocates leave.'
			"
		>
			<template #skeleton><SkeletonStats :count="4" /></template>
			<div class="grid grid-cols-2 gap-3">
				<div
					v-for="(row, index) in timeOff.data?.rows"
					:key="row.leave_type"
					class="flex flex-col gap-3.5 rounded-4 border border-outline-gray-1 p-3"
				>
					<span class="truncate text-sm text-ink-gray-6">{{ row.leave_type }}</span>
					<span class="flex gap-2">
						<span
							class="w-0.5 rounded-full"
							:class="ACCENTS[index % ACCENTS.length]"
						/>
						<span class="flex flex-col gap-0.5">
							<span class="text-xl font-semibold tabular-nums text-ink-gray-9">{{
								days(row.remaining)
							}}</span>
							<span class="text-xs text-ink-gray-6"
								>of {{ days(row.total) }} days available</span
							>
						</span>
					</span>
				</div>
			</div>
		</DataState>
		<div class="min-h-4 grow" />
		<Button
			v-if="canRequest && timeOff.data?.employee"
			class="w-full"
			theme="green"
			variant="subtle"
			icon-left="lucide-plus"
			label="Request time off"
			:href="deskUrl(DocType.LEAVE_APPLICATION)"
		/>
	</SectionCard>
</template>
