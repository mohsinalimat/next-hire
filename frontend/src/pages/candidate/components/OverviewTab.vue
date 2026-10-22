<script setup lang="ts">
import { computed } from "vue";
import { Badge, Button } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import StatusBadge from "../../../components/StatusBadge.vue";
import AvatarRow from "./AvatarRow.vue";
import { DocType } from "../../../constants";
import { deskUrl } from "../../../data/desk";
import { daysAgo, parseDate, shortDate, timeRange } from "../../../data/format";
import { nextInterview, type Candidate, type Interviews } from "../utils/api";

const props = defineProps<{
	candidate: Candidate;
	interviews: Interviews | null;
}>();

const next = computed(() => nextInterview(props.interviews?.interviews));
const when = computed(() => {
	if (!next.value?.date) return "";
	const days = -daysAgo(next.value.date);
	const relative = days === 0 ? "Today" : days === 1 ? "Tomorrow" : `In ${days} days`;
	const weekday = parseDate(next.value.date).toLocaleDateString(undefined, { weekday: "short" });
	return [weekday, timeRange(next.value.from_time, next.value.to_time), relative]
		.filter(Boolean)
		.join(" · ");
});
const tile = computed(() => {
	if (!next.value?.date) return null;
	const date = parseDate(next.value.date);
	return {
		month: date.toLocaleDateString(undefined, { month: "short" }).toUpperCase(),
		day: String(date.getDate()).padStart(2, "0"),
	};
});

// A PDF resume shows inline. Other files and links open in a new tab.
const resumePreview = computed(() => {
	const url = props.candidate.resume_attachment;
	return url && /\.pdf$/i.test(url) ? url : null;
});
const offers = computed(() => props.interviews?.offers ?? []);
const match = computed(() => props.candidate.match);
</script>

<template>
	<div class="flex flex-col gap-4">
		<h2 class="text-lg font-medium text-ink-gray-9">Overview</h2>

		<section
			v-if="next && tile"
			class="flex flex-wrap items-start gap-3 rounded-4 bg-surface-blue-1 px-4 py-3.5"
		>
			<span
				class="flex h-11 w-10 shrink-0 flex-col items-center justify-center rounded-4 border border-outline-gray-2 bg-surface-base"
				aria-hidden="true"
			>
				<span class="text-2xs font-medium text-ink-red-5">{{ tile.month }}</span>
				<span class="text-xl font-semibold text-ink-gray-9">{{ tile.day }}</span>
			</span>
			<div class="flex min-w-0 flex-1 flex-col gap-1">
				<span class="text-sm text-ink-gray-6">Upcoming interview</span>
				<span class="text-base font-medium text-ink-gray-9">{{
					next.title || "Interview"
				}}</span>
				<span class="text-sm text-ink-gray-7">{{ when }}</span>
				<AvatarRow v-if="next.panel.length" :people="next.panel" class="mt-1" />
			</div>
			<Button
				label="Open interview"
				icon-right="lucide-arrow-up-right"
				:href="deskUrl(DocType.INTERVIEW, next.name)"
			/>
		</section>

		<div class="grid grid-cols-[repeat(auto-fit,minmax(min(100%,18.75rem),1fr))] gap-4">
			<SectionCard title="About">
				<p
					v-if="candidate.cover_letter"
					class="whitespace-pre-line text-p-base text-ink-gray-7"
				>
					{{ candidate.cover_letter }}
				</p>
				<p v-else class="text-ink-gray-5">No cover letter.</p>
			</SectionCard>

			<SectionCard v-if="offers.length" title="Offers">
				<ul class="flex flex-col divide-y divide-outline-gray-1">
					<li
						v-for="offer in offers"
						:key="offer.name"
						class="flex items-center justify-between gap-2 py-2 first:pt-0"
					>
						<a
							:href="deskUrl(DocType.JOB_OFFER, offer.name)"
							target="_blank"
							rel="noopener"
							class="flex min-w-0 flex-col hover:underline"
						>
							<span class="truncate text-ink-gray-9">{{
								offer.designation || offer.name
							}}</span>
							<span class="text-xs text-ink-gray-5">{{
								offer.offer_date
									? `Offered ${shortDate(offer.offer_date)}`
									: "Draft"
							}}</span>
						</a>
						<StatusBadge :doctype="DocType.JOB_OFFER" :status="offer.status" />
					</li>
				</ul>
			</SectionCard>
		</div>

		<SectionCard
			title="Skills and match"
			info="Skills found in the resume, and how well they match the job. Each match provider scores one part, the match is their weighted mean."
		>
			<template v-if="match.score != null" #badge>
				<Badge
					:theme="match.score >= 70 ? 'green' : 'gray'"
					:label="`${Math.round(match.score)}% match`"
				/>
			</template>
			<div class="flex flex-col gap-3">
				<div
					v-for="result in match.providers"
					:key="result.provider"
					class="flex flex-col gap-1.5"
				>
					<span class="text-sm text-ink-gray-7">
						{{ result.label }} · {{ Math.round(result.score) }}%
					</span>
					<span
						v-if="result.matched?.length || result.missing?.length"
						class="flex flex-wrap gap-1"
					>
						<Badge
							v-for="item in result.matched ?? []"
							:key="`matched-${item}`"
							theme="green"
							:label="item"
						/>
						<Badge
							v-for="item in result.missing ?? []"
							:key="`missing-${item}`"
							theme="gray"
							:label="item"
							:title="`Missing: ${item}`"
						/>
					</span>
				</div>
				<p
					v-if="!match.providers.length && candidate.skills.length"
					class="text-sm text-ink-gray-6"
				>
					No match score: the job's designation has no skills to compare with.
				</p>
				<div v-if="candidate.skills.length" class="flex flex-col gap-1.5">
					<span class="text-sm text-ink-gray-7">Skills in the resume</span>
					<span class="flex flex-wrap gap-1">
						<Badge v-for="skill in candidate.skills" :key="skill" :label="skill" />
					</span>
				</div>
				<p v-if="!candidate.skills.length" class="text-sm text-ink-gray-6">
					No skills found yet. Skills come from the attached resume after it is read.
				</p>
			</div>
		</SectionCard>

		<SectionCard title="Resume">
			<template v-if="candidate.resume_attachment || candidate.resume_link" #actions>
				<Button
					icon-right="lucide-arrow-up-right"
					label="Open resume"
					:href="candidate.resume_attachment || candidate.resume_link || undefined"
				/>
			</template>
			<iframe
				v-if="resumePreview"
				:src="resumePreview"
				:title="`Resume of ${candidate.applicant_name}`"
				class="h-[45rem] w-full rounded-4 border border-outline-gray-1"
			/>
			<p
				v-else-if="candidate.resume_attachment || candidate.resume_link"
				class="text-ink-gray-5"
			>
				The resume opens in a new tab.
			</p>
			<p v-else class="text-ink-gray-5">No resume attached.</p>
		</SectionCard>
	</div>
</template>
