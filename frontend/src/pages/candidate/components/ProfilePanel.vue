<script setup lang="ts">
import { computed, ref } from "vue";
import { Avatar, Button, call, Dropdown, Rating, Textarea, toast } from "frappe-ui";
import StatusBadge from "../../../components/StatusBadge.vue";
import { DocType, JobApplicantStatus } from "../../../constants";
import { boot, canWrite } from "../../../data/boot";
import { daysAgo, plural, shortDate, timeRange, weekdayDate } from "../../../data/format";
import { jobRoute } from "../../../data/jobs";
import { showError } from "../../../data/notify";
import {
	expectedSalary,
	nextInterview,
	textToHtml,
	type Candidate,
	type Interview,
} from "../utils/api";

const props = defineProps<{
	candidate: Candidate;
	/** Null while loading, or when the user cannot read Interview. */
	interviews: Interview[] | null;
	/** The status being saved, if any. */
	saving: string | null;
}>();
const emit = defineEmits<{ status: [status: string]; stage: [stage: string]; noted: [] }>();

const candidate = computed(() => props.candidate);
// A hired or rejected candidate is out of the process: no Reject button.
const isClosed = computed(() =>
	[JobApplicantStatus.REJECTED, JobApplicantStatus.ACCEPTED].includes(
		candidate.value.status as typeof JobApplicantStatus.REJECTED
	)
);

// The job's stages in order. The current one is listed but cannot be picked.
const stageOptions = computed(() =>
	candidate.value.stages.map((row) => ({
		label: row.stage === candidate.value.stage ? `${row.stage} (current)` : row.stage,
		icon: row.stage === candidate.value.stage ? "lucide-check" : undefined,
		disabled: row.stage === candidate.value.stage,
		onClick: () => emit("stage", row.stage),
	}))
);
const hasStages = computed(() => candidate.value.stages.length > 0);
// The job form opens on its Stages tab (`?edit=stages` on the Job page), for users
// who may edit jobs.
const addStagesRoute = computed(() =>
	candidate.value.job && canWrite(DocType.JOB_OPENING)
		? { ...jobRoute(candidate.value.job.name), query: { edit: "stages" } }
		: null
);
const stageLimit = computed(
	() =>
		candidate.value.stages.find((row) => row.stage === candidate.value.stage)?.time_limit ??
		null
);
const daysInStage = computed(() =>
	candidate.value.stage_since ? Math.max(daysAgo(candidate.value.stage_since), 0) : null
);

const daysInStatus = computed(() => Math.max(daysAgo(candidate.value.status_since), 0));
const next = computed(() => nextInterview(props.interviews));

type Row = { label: string; value: string | null };
// Contact details and salary come only to users who may email the candidate.
const personal = computed<Row[]>(() => [
	...(candidate.value.can_email
		? [
				{ label: "Email", value: candidate.value.email_id },
				{ label: "Phone", value: candidate.value.phone_number },
		  ]
		: []),
	{ label: "Country", value: candidate.value.country },
]);
const profile = computed<Row[]>(() => [
	{ label: "Designation", value: candidate.value.designation },
	...(candidate.value.can_email
		? [{ label: "Expected salary", value: expectedSalary(candidate.value) }]
		: []),
	{ label: "Applied", value: shortDate(candidate.value.creation) },
	{ label: "Source", value: candidate.value.source },
	{ label: "Owner", value: candidate.value.owner?.full_name ?? null },
]);

const note = ref("");
const savingNote = ref(false);
async function addNote() {
	const text = note.value.trim();
	if (!text) return;
	savingNote.value = true;
	try {
		await call("frappe.desk.form.utils.add_comment", {
			reference_doctype: DocType.JOB_APPLICANT,
			reference_name: candidate.value.name,
			content: textToHtml(text),
			comment_email: boot.user,
			comment_by: boot.fullName,
		});
		note.value = "";
		toast.success("Note added");
		emit("noted");
	} catch (error) {
		showError(error, "Could not add the note");
	} finally {
		savingNote.value = false;
	}
}
</script>

<template>
	<div class="flex flex-col gap-4 p-4">
		<div class="flex flex-col items-center gap-1.5 pt-2 text-center">
			<Avatar :label="candidate.applicant_name" size="3xl" />
			<h1 class="mt-1 text-lg font-medium text-ink-gray-9">
				{{ candidate.applicant_name }}
			</h1>
			<StatusBadge :doctype="DocType.JOB_APPLICANT" :status="candidate.status" />
			<p v-if="candidate.stage" class="text-xs text-ink-gray-6">
				Stage <span class="font-medium text-ink-gray-8">{{ candidate.stage }}</span>
				<template v-if="daysInStage != null">
					·
					<span
						:class="
							stageLimit && daysInStage > stageLimit
								? 'font-medium text-ink-red-7'
								: ''
						"
						>{{ plural(daysInStage, "day")
						}}<template v-if="stageLimit"> of {{ stageLimit }}</template></span
					>
				</template>
			</p>
		</div>

		<div v-if="candidate.can_write" class="flex flex-col gap-2">
			<Dropdown v-if="hasStages" :options="stageOptions" class="w-full">
				<Button
					class="w-full"
					icon-left="lucide-arrow-right-left"
					icon-right="lucide-chevron-down"
					label="Move to stage"
					:loading="Boolean(saving)"
				/>
			</Dropdown>
			<template v-else>
				<Button
					class="w-full"
					icon-left="lucide-arrow-right-left"
					label="Move to stage"
					disabled
				/>
				<p class="text-xs text-ink-gray-5">
					This job has no stages yet.
					<RouterLink
						v-if="addStagesRoute"
						:to="addStagesRoute"
						class="text-ink-gray-8 underline"
						>Add stages to the job</RouterLink
					>
				</p>
			</template>
			<Button
				v-if="!isClosed"
				theme="red"
				icon-left="lucide-ban"
				label="Reject"
				:disabled="Boolean(saving)"
				@click="emit('status', JobApplicantStatus.REJECTED)"
			/>
		</div>

		<div class="grid grid-cols-2 gap-2">
			<div class="flex flex-col gap-1 rounded-4 border border-outline-gray-1 px-3 py-2.5">
				<template v-if="candidate.stage && daysInStage != null">
					<span class="text-sm text-ink-gray-5">Time in stage</span>
					<span
						class="text-base font-medium"
						:class="
							stageLimit && daysInStage > stageLimit
								? 'text-ink-red-7'
								: 'text-ink-gray-9'
						"
						>{{ plural(daysInStage, "day")
						}}<template v-if="stageLimit"> of {{ stageLimit }}</template></span
					>
					<span class="truncate text-xs text-ink-gray-5">{{ candidate.stage }}</span>
				</template>
				<template v-else>
					<span class="text-sm text-ink-gray-5">Time in status</span>
					<span class="text-base font-medium text-ink-gray-9">{{
						plural(daysInStatus, "day")
					}}</span>
					<span class="truncate text-xs text-ink-gray-5">{{ candidate.status }}</span>
				</template>
			</div>
			<div class="flex flex-col gap-1 rounded-4 border border-outline-gray-1 px-3 py-2.5">
				<span class="text-sm text-ink-gray-5">Next interview</span>
				<template v-if="next">
					<span class="text-base font-medium text-ink-gray-9">{{
						weekdayDate(next.date!)
					}}</span>
					<span class="truncate text-xs text-ink-gray-5">{{
						timeRange(next.from_time, next.to_time) || next.title
					}}</span>
				</template>
				<span v-else class="text-base text-ink-gray-4">None</span>
			</div>
		</div>

		<section
			v-for="group in [
				{ title: 'Personal info', rows: personal },
				{ title: 'Profile info', rows: profile },
			]"
			:key="group.title"
			class="flex flex-col gap-3 border-t border-outline-gray-1 pt-4"
		>
			<h2 class="text-base font-medium text-ink-gray-9">{{ group.title }}</h2>
			<dl class="grid grid-cols-[8.75rem_minmax(0,1fr)] gap-y-3 text-base">
				<template v-for="row in group.rows" :key="row.label">
					<dt class="text-ink-gray-5">{{ row.label }}</dt>
					<dd
						class="min-w-0 break-words"
						:class="row.value ? 'text-ink-gray-8' : 'text-ink-gray-4'"
					>
						{{ row.value || "Not set" }}
					</dd>
				</template>
				<template v-if="group.title === 'Profile info'">
					<dt class="text-ink-gray-5">Rating</dt>
					<dd>
						<Rating
							v-if="candidate.rating"
							:model-value="candidate.rating"
							:step="0.5"
							size="sm"
							disabled
							:aria-label="`Rating ${candidate.rating} out of 5`"
						/>
						<span v-else class="text-ink-gray-4">Not rated</span>
					</dd>
				</template>
			</dl>
		</section>

		<section class="flex flex-col gap-2 border-t border-outline-gray-1 pt-4">
			<h2 class="text-base font-medium text-ink-gray-9">Notes</h2>
			<Textarea
				v-model="note"
				placeholder="Write a note for the hiring team"
				:rows="3"
				aria-label="Note"
			/>
			<Button
				class="self-end"
				label="Add note"
				:loading="savingNote"
				:disabled="!note.trim()"
				@click="addNote"
			/>
		</section>
	</div>
</template>
