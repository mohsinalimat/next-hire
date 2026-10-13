<script setup lang="ts">
import { ref } from "vue";
import { Avatar, Badge, Button } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonList from "../../../components/skeleton/SkeletonList.vue";
import { useHomeCall, type ApplicantsToReview } from "../utils/api";
import { DocType, JobApplicantStatus } from "../../../constants";
import { ratingStars, setApplicantStatus } from "../../../data/applicant";
import { canWrite } from "../../../data/boot";
import { deskUrl } from "../../../data/desk";
import { relativeTime } from "../../../data/format";

const RING_LENGTH = 113.1;
const GOOD_RATING = 4;

const applicants = useHomeCall<ApplicantsToReview>("get_applicants_to_review", () => ({
	limit: 4,
}));
const canDecide = canWrite(DocType.JOB_APPLICANT);
const busy = ref<{ name: string; status: string } | null>(null);

async function decide(name: string, status: string) {
	busy.value = { name, status };
	if (await setApplicantStatus(name, status)) applicants.reload();
	busy.value = null;
}

function isBusy(name: string, status?: string): boolean {
	return busy.value?.name === name && (!status || busy.value.status === status);
}

function ring(fraction: number | null) {
	const stars = ratingStars(fraction) ?? 0;
	return {
		dash: `${(fraction ?? 0) * RING_LENGTH} ${RING_LENGTH}`,
		color: stars >= GOOD_RATING ? "var(--surface-green-7)" : "var(--surface-amber-6)",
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
				:route="{ name: 'Candidates', query: { stage: JobApplicantStatus.OPEN } }"
			/>
		</template>
		<DataState
			:loading="applicants.pending"
			:refreshing="applicants.refreshing"
			:error="applicants.error?.message"
			:empty="!applicants.data?.rows.length"
			title="No new applicants"
			description="New applications will show here for you to shortlist."
		>
			<template #skeleton><SkeletonList :rows="4" lead="avatar" /></template>
			<div class="flex flex-col">
				<div
					v-for="row in applicants.data?.rows"
					:key="row.name"
					class="flex items-center gap-2.5 border-b border-outline-gray-1 py-2.5 last:border-b-0"
				>
					<span class="relative size-10 shrink-0">
						<svg
							v-if="ratingStars(row.applicant_rating)"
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
								cx="20"
								cy="20"
								r="18"
								fill="none"
								:stroke="ring(row.applicant_rating).color"
								stroke-width="2.5"
								stroke-linecap="round"
								:stroke-dasharray="ring(row.applicant_rating).dash"
							/>
						</svg>
						<Avatar
							:label="row.applicant_name"
							size="lg"
							class="absolute inset-[5px]"
						/>
					</span>
					<a
						:href="deskUrl(DocType.JOB_APPLICANT, row.name)"
						target="_blank"
						rel="noopener"
						class="flex min-w-0 grow flex-col gap-1"
					>
						<span class="flex items-center gap-1.5">
							<span class="truncate text-base font-medium text-ink-gray-9">{{
								row.applicant_name
							}}</span>
							<Badge
								v-if="ratingStars(row.applicant_rating)"
								size="sm"
								:theme="
									(ratingStars(row.applicant_rating) ?? 0) >= GOOD_RATING
										? 'green'
										: 'gray'
								"
								:label="`${ratingStars(row.applicant_rating)}/5`"
							/>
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
					</a>
					<template v-if="canDecide">
						<Button
							variant="subtle"
							icon="lucide-x"
							:aria-label="`Reject ${row.applicant_name}`"
							:loading="isBusy(row.name, JobApplicantStatus.REJECTED)"
							:disabled="isBusy(row.name)"
							@click="decide(row.name, JobApplicantStatus.REJECTED)"
						/>
						<Button
							theme="green"
							variant="subtle"
							label="Shortlist"
							:loading="isBusy(row.name, JobApplicantStatus.SHORTLISTED)"
							:disabled="isBusy(row.name)"
							@click="decide(row.name, JobApplicantStatus.SHORTLISTED)"
						/>
					</template>
				</div>
			</div>
		</DataState>
	</SectionCard>
</template>
