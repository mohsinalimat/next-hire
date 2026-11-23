<script setup lang="ts">
import { computed, ref } from "vue";
import { Badge, Button, call, Dropdown, Progress, Textarea, toast } from "frappe-ui";
import type { RouteLocationRaw } from "vue-router";
import UserAvatar from "../../../components/UserAvatar.vue";
import StatusBadge from "../../../components/StatusBadge.vue";
import ProfileField from "./ProfileField.vue";
import MatchDialog from "./MatchDialog.vue";
import OtherApplicationsDialog from "./OtherApplicationsDialog.vue";
import {
	DocType,
	EMPLOYEE_REFERRAL_SOURCE,
	JobApplicantStatus,
	LinkDocType,
} from "../../../constants";
import { boot, canWrite } from "../../../data/boot";
import {
	daysAgo,
	plural,
	shortDate,
	textToHtml,
	timeRange,
	weekdayDate,
} from "../../../data/format";
import { jobRoute } from "../../../data/jobs";
import { candidateRoute } from "../../../data/candidates";
import { showError } from "../../../data/notify";
import {
	aiResult,
	expectedSalary,
	FLAG_LABELS,
	matchLevel,
	nextInterview,
	type Candidate,
	type FieldEdit,
	type Interview,
} from "../utils/api";

const props = defineProps<{
	candidate: Candidate;
	/** Null while loading, or when the user cannot read Interview. */
	interviews: Interview[] | null;
	/** The status being saved, if any. */
	saving: string | null;
}>();
const emit = defineEmits<{
	status: [status: string];
	stage: [stage: string];
	noted: [];
	/** A profile field was saved. */
	saved: [];
}>();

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

// The site's statuses; the current one is listed but cannot be picked. Rejected goes
// through the Reject dialog (the parent asks for the reason).
const statusOptions = computed(() =>
	candidate.value.statuses.map((status) => ({
		label: status === candidate.value.status ? `${status} (current)` : status,
		icon: status === candidate.value.status ? "lucide-check" : undefined,
		disabled: status === candidate.value.status,
		onClick: () => emit("status", status),
	}))
);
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

const stageBarColor = computed(() => {
	if (!stageLimit.value || daysInStage.value == null) return "";
	const used = daysInStage.value / stageLimit.value;
	if (used > 1) return "[&_[role=progressbar]>div]:!bg-surface-red-6";
	if (used >= 0.6) return "[&_[role=progressbar]>div]:!bg-surface-orange-6";
	return "[&_[role=progressbar]>div]:!bg-surface-green-6";
});

const daysInStatus = computed(() => Math.max(daysAgo(candidate.value.status_since), 0));
const next = computed(() => nextInterview(props.interviews));

type Row = {
	label: string;
	display: string | null;
	edit?: FieldEdit | null;
	/** A range's second field, beside `edit` (the expected salary). */
	pair?: FieldEdit | null;
	/** Opens this page when the value is clicked (a linked record). */
	to?: RouteLocationRaw | null;
};

/** The field as an in-place edit, when the user may change it (`editable`). */
function editOf(
	field: keyof Candidate & string,
	kind: FieldEdit["kind"],
	link?: { doctype: string; valueLabel?: string | null; valueImage?: string | null }
): FieldEdit | null {
	if (!candidate.value.editable.includes(field)) return null;
	const value = candidate.value[field] as string | number | null;
	return { field, kind, value, ...link };
}
const salaryEditable = computed(() =>
	["currency", "lower_range", "upper_range"].every((field) =>
		candidate.value.editable.includes(field)
	)
);
const isReferral = computed(
	() =>
		candidate.value.source === EMPLOYEE_REFERRAL_SOURCE || Boolean(candidate.value.source_name)
);

// Contact details come only to users who may email the candidate; the expected
// salary only to users who may read the salary fields (`can_see_salary`). A user
// with write on the candidate edits the fields in place (`editable`), as in Desk.
const personal = computed<Row[]>(() => [
	...(candidate.value.can_email
		? [
				{
					label: "Email",
					display: candidate.value.email_id,
					edit: editOf("email_id", "email"),
				},
				{
					label: "Phone",
					display: candidate.value.phone_number,
					edit: editOf("phone_number", "phone"),
				},
		  ]
		: []),
	{
		label: "Country",
		display: candidate.value.country,
		edit: editOf("country", "link", { doctype: LinkDocType.COUNTRY }),
	},
]);
// The owner is an assignment (ToDo), not a field: `set_owner` changes it.
const owner = computed<Row>(() => ({
	label: "Owner",
	display: candidate.value.assignee?.full_name ?? null,
	edit: candidate.value.can_write
		? {
				field: "assignee",
				kind: "link",
				value: candidate.value.assignee?.user ?? null,
				doctype: LinkDocType.USER,
				valueLabel: candidate.value.assignee?.full_name,
				valueImage: candidate.value.assignee?.image,
				// Desk users only (`search_users`), the hiring team first.
				hiringFirst: true,
				save: (user) =>
					call("next_hire.api.candidate.set_owner", {
						name: candidate.value.name,
						user: user || null,
					}),
		  }
		: null,
}));

const UTM_LABELS = {
	source: "Source",
	medium: "Medium",
	campaign: "Campaign",
	term: "Term",
	content: "Content",
} as const;
// Only the UTM parts the candidate's link carried.
const campaign = computed<Row[]>(() =>
	(Object.keys(UTM_LABELS) as (keyof typeof UTM_LABELS)[])
		.filter((part) => candidate.value.utm[part])
		.map((part) => ({ label: UTM_LABELS[part], display: candidate.value.utm[part] ?? null }))
);

const profile = computed<Row[]>(() => [
	owner.value,
	{
		label: "Designation",
		display: candidate.value.designation,
		edit: editOf("designation", "link", { doctype: LinkDocType.DESIGNATION }),
	},
	{
		label: "Current title",
		display: candidate.value.custom_nh_current_title,
		edit: editOf("custom_nh_current_title", "text"),
	},
	{
		label: "Current company",
		display: candidate.value.custom_nh_current_company,
		edit: editOf("custom_nh_current_company", "text"),
	},
	...(candidate.value.can_see_salary && salaryEditable.value
		? [
				{
					label: "Expected salary",
					display: expectedSalary(candidate.value),
					edit: editOf("lower_range", "number"),
					pair: editOf("upper_range", "number"),
				},
				{
					label: "Salary currency",
					display: candidate.value.currency,
					edit: editOf("currency", "link", { doctype: LinkDocType.CURRENCY }),
				},
		  ]
		: candidate.value.can_see_salary
		? [{ label: "Expected salary", display: expectedSalary(candidate.value) }]
		: []),
	{ label: "Applied", display: shortDate(candidate.value.creation) },
	{
		label: "Source",
		display: candidate.value.source,
		edit: editOf("source", "link", { doctype: LinkDocType.JOB_APPLICANT_SOURCE }),
	},
	// A referral link sets Source Name to the employee who referred them.
	...(isReferral.value
		? [
				{
					label: "Referred by",
					display: candidate.value.referrer?.name ?? null,
					edit: editOf("source_name", "link", {
						doctype: LinkDocType.EMPLOYEE,
						valueLabel: candidate.value.referrer?.name,
						valueImage: candidate.value.referrer?.image,
					}),
				},
		  ]
		: []),
	...(candidate.value.previous_application
		? [
				{
					label: "Applied before",
					display: [
						candidate.value.previous_application.job_title,
						shortDate(candidate.value.previous_application.applied_on),
					]
						.filter(Boolean)
						.join(" · "),
					to: candidateRoute(candidate.value.previous_application.name),
				},
		  ]
		: []),
	...(candidate.value.assignment_deadline
		? [
				{
					label: "Assignment due",
					display: shortDate(candidate.value.assignment_deadline),
				},
		  ]
		: []),
	...(candidate.value.rejection_reason
		? [{ label: "Rejection reason", display: candidate.value.rejection_reason }]
		: []),
]);

// The sidebar shows the score and the first skills, the job's matched ones first;
// the dialog shows the rest.
const SKILLS_SHOWN = 8;
const showMatch = ref(false);
const matchedSkills = computed(
	() =>
		new Set(
			candidate.value.match.providers
				.flatMap((result) => result.matched ?? [])
				.map((skill) => skill.toLowerCase())
		)
);
const sidebarSkills = computed(() =>
	[...candidate.value.skills]
		.sort(
			(a, b) =>
				Number(matchedSkills.value.has(b.toLowerCase())) -
				Number(matchedSkills.value.has(a.toLowerCase()))
		)
		.slice(0, SKILLS_SHOWN)
);
const level = computed(() => matchLevel(candidate.value.match.score));

const aiReason = computed(() => aiResult(candidate.value.match)?.reason || "");
// Red badges: what the resume hides or says to an AI, and an assessment to check first.
const warnings = computed(() => {
	const kinds = [...new Set(candidate.value.resume_flags.map((flag) => flag.kind))];
	const labels = kinds.map((kind) => FLAG_LABELS[kind] ?? kind);
	if (aiResult(candidate.value.match)?.check?.length) labels.push("Check this one");
	return labels;
});

// The same email applied again or to other jobs: shown first, so HR sees it is the same person.
const others = computed(() => candidate.value.other_applications);
const showOthers = ref(false);
const othersLabel = computed(() => {
	const { count, more } = others.value;
	return more ? `Applied ${count}+ other times` : `Applied ${plural(count, "other time")}`;
});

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
			<UserAvatar :label="candidate.applicant_name" size="3xl" />
			<h1 class="mt-1 text-lg font-medium text-ink-gray-9">
				{{ candidate.applicant_name }}
			</h1>
			<div class="flex flex-wrap items-center justify-center gap-1.5">
				<StatusBadge :doctype="DocType.JOB_APPLICANT" :status="candidate.status" />
				<button
					v-if="others.count"
					type="button"
					class="rounded-4 focus-visible:ring-2 focus-visible:ring-outline-gray-3"
					@click="showOthers = true"
				>
					<Badge theme="amber" :label="othersLabel">
						<template #prefix>
							<span class="lucide-copy size-3" aria-hidden="true" />
						</template>
					</Badge>
				</button>
			</div>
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
			<Dropdown :options="statusOptions" class="w-full">
				<Button
					class="w-full"
					icon-left="lucide-circle-dot"
					icon-right="lucide-chevron-down"
					label="Change status"
					:loading="Boolean(saving)"
				/>
			</Dropdown>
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
					<Progress
						v-if="stageLimit"
						class="mt-1.5"
						:class="stageBarColor"
						:value="Math.min((daysInStage / stageLimit) * 100, 100)"
						size="md"
					/>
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
				<span v-else class="text-base text-ink-gray-6">None</span>
			</div>
		</div>

		<section
			v-for="group in [
				{ title: 'Personal info', rows: personal },
				{ title: 'Profile info', rows: profile },
				{ title: 'Campaign', rows: campaign },
			].filter((group) => group.rows.length)"
			:key="group.title"
			class="flex flex-col gap-3 border-t border-outline-gray-1 pt-4"
		>
			<h2 class="text-base font-medium text-ink-gray-9">{{ group.title }}</h2>
			<dl class="grid grid-cols-[8.75rem_minmax(0,1fr)] items-start gap-y-2 text-base">
				<ProfileField
					v-for="row in group.rows"
					:key="row.label"
					:label="row.label"
					:display="row.display"
					:edit="row.edit"
					:pair="row.pair"
					:to="row.to"
					:applicant="candidate.name"
					@saved="emit('saved')"
				/>
			</dl>
		</section>

		<section class="flex flex-col gap-2 border-t border-outline-gray-1 pt-4">
			<h2 class="text-base font-medium text-ink-gray-9">Skills and match</h2>
			<button
				type="button"
				class="-mx-2 flex flex-col gap-2.5 rounded-4 px-2 py-2 text-left hover:bg-surface-gray-1 focus-visible:ring-2 focus-visible:ring-outline-gray-3"
				:aria-label="`Skills and match of ${candidate.applicant_name}: open the details`"
				@click="showMatch = true"
			>
				<span v-if="candidate.match.score != null" class="flex items-center gap-2">
					<span class="text-lg font-semibold tabular-nums text-ink-gray-9"
						>{{ Math.round(candidate.match.score) }}%</span
					>
					<Badge :theme="level.theme" :label="level.label" />
					<span
						class="lucide-chevron-right ml-auto size-4 text-ink-gray-5"
						aria-hidden="true"
					/>
				</span>
				<span v-if="warnings.length" class="flex flex-wrap gap-1.5">
					<Badge v-for="label in warnings" :key="label" theme="red" :label="label">
						<template #prefix>
							<span class="lucide-triangle-alert size-3" aria-hidden="true" />
						</template>
					</Badge>
				</span>
				<span v-if="aiReason" class="flex items-start gap-1.5 text-sm text-ink-gray-7">
					<span
						class="lucide-sparkles mt-0.5 size-3.5 shrink-0 text-ink-violet-7"
						aria-hidden="true"
					/>
					<span>{{ aiReason }}</span>
				</span>
				<span v-if="sidebarSkills.length" class="flex flex-wrap gap-1.5">
					<Badge
						v-for="skill in sidebarSkills"
						:key="skill"
						:theme="matchedSkills.has(skill.toLowerCase()) ? 'green' : 'gray'"
						:label="skill"
					/>
					<Badge
						v-if="candidate.skills.length > SKILLS_SHOWN"
						:label="`+${candidate.skills.length - SKILLS_SHOWN} more`"
					/>
				</span>
				<span v-else class="text-sm text-ink-gray-5">
					No skills found yet. They come from the resume once it is read.
				</span>
				<span class="text-xs text-ink-gray-5">
					{{
						candidate.match.score != null
							? "Green skills are ones the job asks for. See what matched and what is missing."
							: "See the skills found in the resume."
					}}
				</span>
			</button>
			<MatchDialog v-model:open="showMatch" :candidate="candidate" />
			<OtherApplicationsDialog
				v-if="others.count"
				v-model:open="showOthers"
				:candidate="candidate"
			/>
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
