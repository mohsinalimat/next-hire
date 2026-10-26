<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Badge, Button, Spinner } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import StatusBadge from "../../../components/StatusBadge.vue";
import AvatarRow from "./AvatarRow.vue";
import { DocType } from "../../../constants";
import { openRecord } from "../../../data/recordDialog";
import { interviewRoute } from "../../../data/interviews";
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
// The attached file can be gone (deleted, or its storage moved): check it before the
// preview shows, so the tab never embeds the server's "Not Found" page. Only the
// status is read; the download is cancelled. Only a 404 or 410 counts as missing: an
// external file the browser may not probe (CORS) can still open, so it stays unknown.
const resumeFile = ref<"checking" | "found" | "missing" | "unknown" | null>(null);
const MISSING_STATUSES = [404, 410];
watch(
	() => props.candidate.resume_attachment,
	async (url) => {
		if (!url) return (resumeFile.value = null);
		resumeFile.value = "checking";
		const controller = new AbortController();
		try {
			const response = await fetch(url, { signal: controller.signal });
			if (url !== props.candidate.resume_attachment) return;
			resumeFile.value = response.ok
				? "found"
				: MISSING_STATUSES.includes(response.status)
				? "missing"
				: "unknown";
		} catch {
			if (url === props.candidate.resume_attachment) resumeFile.value = "unknown";
		} finally {
			controller.abort();
		}
	},
	{ immediate: true }
);
// "Open resume": not for a missing file, nor a resume link that is the same address.
const resumeUrl = computed(() => {
	const { resume_attachment: file, resume_link: link } = props.candidate;
	if (resumeFile.value !== "missing") return file || link;
	return link && link !== file ? link : null;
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
			<Button label="Open interview" :route="interviewRoute(next.name, next.date)" />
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
						<button
							type="button"
							class="flex min-w-0 flex-col text-left hover:underline"
							@click="openRecord(DocType.JOB_OFFER, offer.name)"
						>
							<span class="truncate text-ink-gray-9">{{
								offer.designation || offer.name
							}}</span>
							<span class="text-xs text-ink-gray-5">{{
								offer.offer_date
									? `Offered ${shortDate(offer.offer_date)}`
									: "Draft"
							}}</span>
						</button>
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
			<template v-if="resumeUrl && resumeFile !== 'checking'" #actions>
				<Button icon-right="lucide-arrow-up-right" label="Open resume" :href="resumeUrl" />
			</template>
			<div v-if="resumeFile === 'checking'" class="flex justify-center py-10">
				<Spinner class="size-5 text-ink-gray-5" aria-label="Loading the resume" />
			</div>
			<p v-else-if="resumeFile === 'missing'" class="text-ink-gray-5">
				The resume file could not be found. It may have been moved or deleted; attach it
				again on the candidate.
			</p>
			<iframe
				v-else-if="resumePreview"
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
