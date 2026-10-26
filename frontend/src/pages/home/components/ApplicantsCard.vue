<script setup lang="ts">
import { Avatar, Badge, Button } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonList from "../../../components/skeleton/SkeletonList.vue";
import { useHomeCall, type ApplicantsToReview } from "../utils/api";
import { JobApplicantStatus } from "../../../constants";
import { candidateRoute } from "../../../data/candidates";
import { relativeTime } from "../../../data/format";

// The ring's circumference: 2π times its radius (18).
const RING_LENGTH = 2 * Math.PI * 18;
// A match at or above this percent shows green.
const GOOD_MATCH = 70;

const applicants = useHomeCall<ApplicantsToReview>("get_applicants_to_review", () => ({
	limit: 4,
}));

type Row = ApplicantsToReview["rows"][number];

function ring(row: Row) {
	const score = Math.min(Math.max(row.match_score ?? 0, 0), 100);
	return {
		// A score under 1% draws no arc: its round ends would still paint a dot.
		show: Math.round(score) > 0,
		dash: `${(score / 100) * RING_LENGTH} ${RING_LENGTH}`,
		color: score >= GOOD_MATCH ? "var(--surface-green-7)" : "var(--surface-amber-6)",
	};
}
</script>

<template>
	<SectionCard title="Applicants to review">
		<template v-if="applicants.data?.new" #badge>
			<Badge :label="`${applicants.data.new} new`" />
		</template>
		<template #actions>
			<Button
				variant="ghost"
				label="View all →"
				:route="{
					name: 'Candidates',
					query: { filters: JSON.stringify([['status', '=', JobApplicantStatus.OPEN]]) },
				}"
			/>
		</template>
		<DataState
			:loading="applicants.pending"
			:refreshing="applicants.refreshing"
			:error="applicants.error?.message"
			:empty="!applicants.data?.rows.length"
			title="No new applicants"
			description="New applications will show here for you to review."
		>
			<template #skeleton><SkeletonList :rows="4" lead="avatar" /></template>
			<div class="flex flex-col">
				<div
					v-for="row in applicants.data?.rows"
					:key="row.name"
					class="flex items-center gap-2.5 border-b border-outline-gray-1 py-2.5 last:border-b-0"
				>
					<!-- The avatar is centred in the ring, whatever its size. -->
					<span class="relative grid size-10 shrink-0 place-items-center">
						<svg
							v-if="row.match_score != null"
							viewBox="0 0 40 40"
							class="absolute inset-0 -rotate-90"
							aria-hidden="true"
						>
							<circle
								cx="20"
								cy="20"
								r="18"
								fill="none"
								stroke="var(--outline-gray-2)"
								stroke-width="2.5"
							/>
							<circle
								v-if="ring(row).show"
								cx="20"
								cy="20"
								r="18"
								fill="none"
								:stroke="ring(row).color"
								stroke-width="2.5"
								stroke-linecap="round"
								:stroke-dasharray="ring(row).dash"
							/>
						</svg>
						<Avatar :label="row.applicant_name" size="lg" />
					</span>
					<RouterLink
						:to="candidateRoute(row.name)"
						class="flex min-w-0 grow flex-col gap-1"
					>
						<span class="flex items-center gap-1.5">
							<span class="truncate text-base font-medium text-ink-gray-9">{{
								row.applicant_name
							}}</span>
							<Badge
								v-if="row.match_score != null"
								size="sm"
								:theme="row.match_score >= GOOD_MATCH ? 'green' : 'gray'"
								:label="`${Math.round(row.match_score)}% match`"
							/>
							<Badge v-if="row.is_new" size="sm" theme="blue" label="New" />
						</span>
						<span class="truncate text-xs text-ink-gray-5">
							{{
								[
									row.job_name || row.job_title,
									row.source,
									relativeTime(row.creation),
								]
									.filter(Boolean)
									.join(" · ")
							}}
						</span>
					</RouterLink>
				</div>
			</div>
		</DataState>
	</SectionCard>
</template>
