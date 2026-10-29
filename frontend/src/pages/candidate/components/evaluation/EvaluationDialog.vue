<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Button, call, Dialog, Dropdown, Spinner, toast } from "frappe-ui";
import FormSkillsStep from "../../../../components/evaluation/FormSkillsStep.vue";
import FormQuestionsStep from "../../../../components/evaluation/FormQuestionsStep.vue";
import FormReviewStep from "../../../../components/evaluation/FormReviewStep.vue";
import EvaluateStep from "./EvaluateStep.vue";
import VerdictBadge from "./VerdictBadge.vue";
import type { Verdict } from "../../../../constants";
import { useCachedCall } from "../../../../data/call";
import { plural } from "../../../../data/format";
import { showError } from "../../../../data/notify";
import {
	EVALUATION_API,
	answerComplete,
	evaluationScore,
	formItems,
	panelMinutes,
	type Answer,
	type Evaluation,
	type FormSkill,
	type QueueItem,
} from "../../utils/evaluation";

/**
 * The Evaluate modal (the design's Questions modal, Alt C). Steps 1 to 3 set up the
 * Interview Type's form (skills, questions, review), for users who may edit the type.
 * Step 4 is the form a panelist fills, and its summary once submitted. The candidate
 * menu switches to the user's other interviews waiting for their evaluation.
 */
const props = defineProps<{ interview: string | null }>();
const open = defineModel<boolean>("open", { default: false });
const emit = defineEmits<{ submitted: [interview: string] }>();

type Step = "skills" | "questions" | "review" | "evaluate" | "done";
const SETUP_STEPS: { step: Step; label: string }[] = [
	{ step: "skills", label: "Skills" },
	{ step: "questions", label: "Questions" },
	{ step: "review", label: "Review" },
];

const current = ref<string | null>(null);
watch(
	open,
	(isOpen) => {
		if (isOpen) current.value = props.interview;
	},
	{ immediate: true }
);

const evaluation = useCachedCall<Evaluation>(
	EVALUATION_API + "get_evaluation",
	() => ({ interview: current.value }),
	() => open.value && Boolean(current.value)
);
const data = computed(() => evaluation.data);

const step = ref<Step>("evaluate");
const draft = ref<FormSkill[]>([]);
const noteOnNo = ref(true);
const focusSkill = ref<string | null>(null);
const answers = ref<Answer[]>([]);
const recommendation = ref<Verdict | null>(null);
const comment = ref("");
const section = ref(0);
// Came to the form from the editor: the footer goes back to the review.
const previewing = ref(false);

/** Fills the modal from a loaded interview. `keep` keeps the answers given so far. */
function start(loaded: Evaluation, keep = false) {
	const form = loaded.form;
	draft.value = form.skills.map((row) => ({ ...row, questions: [...row.questions] }));
	noteOnNo.value = form.note_on_no;
	const given: Answer[] = keep
		? answers.value
		: (loaded.mine?.answers ?? []).map((row) => ({ ...row, note: row.note ?? "" }));
	answers.value = formItems(form).map((item) => {
		const old = given.find(
			(row) => row.skill === item.skill && (row.question ?? null) === item.question
		);
		return old ? { ...item, verdict: old.verdict, note: old.note ?? "" } : item;
	});
	section.value = 0;
	if (keep) return;
	recommendation.value = loaded.mine?.recommendation ?? null;
	comment.value = loaded.mine?.comment ?? "";
	previewing.value = false;
	submitted.value = null;
	step.value = !form.skills.length && form.can_edit ? "skills" : "evaluate";
}
// A new interview (or the modal opened again) starts over.
watch(
	() => (open.value ? data.value?.interview.name ?? null : null),
	(name) => {
		if (name && data.value) start(data.value);
	}
);

const isSetup = computed(() => SETUP_STEPS.some((row) => row.step === step.value));
const stepIndex = computed(() => SETUP_STEPS.findIndex((row) => row.step === step.value));

function formKey(skills: FormSkill[], note: boolean) {
	return JSON.stringify([
		skills.map((row) => [row.skill, row.questions.map((q) => q.question)]),
		note,
	]);
}
const formDirty = computed(
	() =>
		Boolean(data.value) &&
		formKey(draft.value, noteOnNo.value) !==
			formKey(data.value!.form.skills, data.value!.form.note_on_no)
);

const title = computed(() => {
	if (!data.value) return "Evaluate";
	return isSetup.value
		? "Set up the evaluation form"
		: `Evaluate ${data.value.interview.applicant_name}`;
});
const subtitle = computed(() => {
	const info = data.value?.interview;
	if (!info) return "";
	if (isSetup.value) return `${info.interview_type} · panelists fill this after each interview`;
	return [info.round, info.job_title, data.value?.blocker ? "preview" : ""]
		.filter(Boolean)
		.join(" · ");
});

// ---- Form editor ----
const questionCount = computed(() =>
	draft.value.reduce((sum, row) => sum + row.questions.length, 0)
);
const skillsNoteWarn = computed(() => draft.value.length < 2 || draft.value.length > 5);

function goQuestions() {
	focusSkill.value = draft.value[0]?.skill ?? null;
	step.value = "questions";
}
function editSkill(skill: string) {
	focusSkill.value = skill;
	step.value = "questions";
}

const saving = ref(false);
async function saveAndPreview() {
	const loaded = data.value;
	if (!loaded) return;
	if (formDirty.value) {
		saving.value = true;
		try {
			await call(EVALUATION_API + "save_form", {
				interview_type: loaded.interview.interview_type,
				skills: JSON.stringify(draft.value.map((row) => row.skill)),
				questions: JSON.stringify(
					draft.value.flatMap((row) =>
						row.questions.map((item) => ({
							question: item.question,
							skill: row.skill,
						}))
					)
				),
				note_on_no: noteOnNo.value ? 1 : 0,
			});
			await evaluation.reload();
			if (evaluation.data) start(evaluation.data, true);
			toast.success("Evaluation form saved");
		} catch (error) {
			showError(error, "Could not save the form");
			return;
		} finally {
			saving.value = false;
		}
	}
	previewing.value = true;
	step.value = "evaluate";
}

// ---- Evaluate ----
const lastSection = computed(() => data.value?.form.skills.length ?? 0);
function firstIncomplete(): number | null {
	const form = data.value?.form;
	if (!form) return null;
	const index = form.skills.findIndex((row) =>
		answers.value.some(
			(answer) => answer.skill === row.skill && !answerComplete(answer, form.note_on_no)
		)
	);
	if (index >= 0) return index;
	return recommendation.value ? null : form.skills.length;
}
const missing = computed(() => {
	const form = data.value?.form;
	if (!form) return 0;
	return (
		answers.value.filter((answer) => !answerComplete(answer, form.note_on_no)).length +
		(recommendation.value ? 0 : 1)
	);
});
const evaluateNote = computed(() => {
	if (data.value?.blocker) return data.value.blocker;
	if (missing.value) return `${missing.value} still to rate before you can submit`;
	if (data.value?.mine) return "Already submitted. Changes update the evaluation.";
	return "All rated";
});
const nextLabel = computed(() => {
	if (section.value < lastSection.value) {
		const next = data.value?.form.skills[section.value + 1]?.skill ?? "Overall";
		return `Next: ${next}`;
	}
	return data.value?.mine ? "Update evaluation" : "Submit evaluation";
});

const submitting = ref(false);
const submitted = ref<{ score: number | null } | null>(null);
async function next() {
	if (section.value < lastSection.value) {
		section.value++;
		return;
	}
	const gap = firstIncomplete();
	if (gap !== null) {
		section.value = gap;
		return;
	}
	await submit();
}

async function submit() {
	const loaded = data.value;
	if (!loaded || loaded.blocker) return;
	submitting.value = true;
	try {
		const result = await call<{ name: string; score: number | null }>(
			EVALUATION_API + "submit_evaluation",
			{
				interview: loaded.interview.name,
				recommendation: recommendation.value,
				answers: JSON.stringify(
					answers.value.map(({ skill, question, verdict, note }) => ({
						skill,
						question,
						verdict,
						note,
					}))
				),
				comment: comment.value,
			}
		);
		submitted.value = { score: result.score };
		step.value = "done";
		emit("submitted", loaded.interview.name);
		// The user's evaluation and the menu change.
		evaluation.reload();
	} catch (error) {
		showError(error, "Could not submit the evaluation");
	} finally {
		submitting.value = false;
	}
}

// ---- Candidate menu and the summary ----
function dueLabel(item: QueueItem): string {
	if (item.submitted) return "Submitted";
	if (!item.ended) return "Later today";
	if (item.days_late > 0) return `${plural(item.days_late, "day")} late`;
	return "Due today";
}
const queue = computed(() => data.value?.queue ?? []);
const candidateOptions = computed(() =>
	queue.value.map((item) => ({
		label: `${item.applicant_name} · ${item.round ?? "Interview"} · ${dueLabel(item)}`,
		onClick: () => (current.value = item.interview),
	}))
);
const position = computed(() => {
	const index = queue.value.findIndex((item) => item.interview === current.value);
	return index >= 0 ? `${index + 1} of ${queue.value.length}` : "";
});
const nextInQueue = computed(
	() => queue.value.find((item) => !item.submitted && item.interview !== current.value) ?? null
);
const score = computed(
	() => submitted.value?.score ?? evaluationScore(answers.value, recommendation.value)
);

function close() {
	open.value = false;
}
</script>

<template>
	<Dialog v-model:open="open" :title="title" size="4xl" :dismissible="!saving && !submitting">
		<Dialog.Description
			class="-mt-2 mb-3 flex flex-wrap items-center gap-2 text-p-base text-ink-gray-6"
		>
			<span class="flex-1">{{ subtitle }}</span>
			<Dropdown v-if="!isSetup && queue.length > 1" :options="candidateOptions" align="end">
				<Button
					icon-right="lucide-chevron-down"
					:aria-label="`Candidates to evaluate, ${position}`"
				>
					{{ data?.interview.applicant_name }}
					<span class="text-ink-gray-5">{{ position }}</span>
				</Button>
			</Dropdown>
		</Dialog.Description>

		<ol v-if="isSetup" class="mb-4 flex items-center gap-2" aria-label="Steps">
			<template v-for="(row, index) in SETUP_STEPS" :key="row.step">
				<li v-if="index" class="h-px w-8 bg-surface-gray-3" aria-hidden="true" />
				<li>
					<Button
						variant="ghost"
						:aria-current="row.step === step ? 'step' : undefined"
						:disabled="!draft.length && index > 0"
						@click="row.step === 'questions' ? goQuestions() : (step = row.step)"
					>
						<template #prefix>
							<span
								class="flex size-5 items-center justify-center rounded-full text-xs"
								:class="
									index < stepIndex
										? 'bg-surface-green-2 text-ink-green-7'
										: row.step === step
										? 'bg-surface-gray-10 text-ink-base dark:text-ink-gray-1'
										: 'bg-surface-gray-2 text-ink-gray-6'
								"
							>
								<span
									v-if="index < stepIndex"
									class="lucide-check size-3"
									aria-hidden="true"
								/>
								<template v-else>{{ index + 1 }}</template>
							</span>
						</template>
						{{ row.label }}
					</Button>
				</li>
			</template>
		</ol>

		<!-- A fixed height, so the dialog keeps its size from step to step and scrolls inside. -->
		<div class="-mx-4 h-[min(36rem,calc(100dvh-16rem))] overflow-y-auto px-4 sm:-mx-6 sm:px-6">
			<div
				v-if="evaluation.pending || (open && !data && !evaluation.error)"
				class="flex h-64 items-center justify-center"
			>
				<Spinner class="size-5 text-ink-gray-5" aria-label="Loading the evaluation" />
			</div>
			<p v-else-if="!data" class="py-10 text-center text-ink-gray-6">
				Could not load this evaluation.
			</p>
			<div
				v-else
				:class="{ 'pointer-events-none opacity-60': evaluation.refreshing && !submitted }"
			>
				<FormSkillsStep v-if="step === 'skills'" v-model="draft" />
				<FormQuestionsStep
					v-else-if="step === 'questions'"
					v-model="draft"
					v-model:skill="focusSkill"
					:can-add="data.form.can_add_questions"
				/>
				<FormReviewStep
					v-else-if="step === 'review'"
					v-model="draft"
					v-model:note-on-no="noteOnNo"
					@edit="editSkill"
				/>
				<template v-else-if="step === 'evaluate'">
					<p
						v-if="!data.form.skills.length"
						class="py-10 text-center text-p-base text-ink-gray-6"
					>
						{{ data.blocker }}
					</p>
					<EvaluateStep
						v-else
						v-model:answers="answers"
						v-model:recommendation="recommendation"
						v-model:comment="comment"
						v-model:section="section"
						:form="data.form"
						:applicant-name="data.interview.applicant_name"
						:job-title="data.interview.job_title"
					/>
				</template>
				<div v-else class="flex flex-col gap-4" role="status">
					<div class="flex items-center gap-3">
						<span
							class="flex size-9 items-center justify-center rounded-full bg-surface-green-2 text-ink-green-7"
							aria-hidden="true"
						>
							<span class="lucide-check size-5" />
						</span>
						<span class="flex flex-col">
							<span class="text-lg font-medium text-ink-gray-9"
								>Your feedback for {{ data.interview.applicant_name }} is in</span
							>
							<span class="text-p-sm text-ink-gray-6"
								>It counts toward the score and recommendation on the Evaluation
								tab.</span
							>
						</span>
					</div>
					<div class="flex flex-col rounded-4 border border-outline-gray-1">
						<div
							class="flex items-center gap-3 border-b border-outline-gray-1 px-4 py-3"
						>
							<span class="flex flex-1 flex-col">
								<span class="text-base font-medium text-ink-gray-9"
									>Overall recommendation</span
								>
								<span class="text-sm text-ink-gray-5">
									{{ answers.length }} of {{ answers.length }} rated ·
									{{ data.interview.round ?? data.interview.interview_type }}
								</span>
							</span>
							<VerdictBadge v-if="recommendation" :verdict="recommendation" />
							<span class="text-lg font-medium tabular-nums text-ink-gray-9"
								>{{ score ?? "—"
								}}<span class="text-sm text-ink-gray-5"> / 5</span></span
							>
						</div>
						<ol class="flex flex-col divide-y divide-outline-gray-1">
							<li
								v-for="(answer, index) in answers"
								:key="`${answer.skill}|${answer.question}`"
								class="flex items-center gap-3 px-4 py-2"
							>
								<span class="w-8 text-sm tabular-nums text-ink-gray-5"
									>Q{{ index + 1 }}</span
								>
								<span class="flex-1 text-p-sm text-ink-gray-8">{{
									answer.question ?? answer.skill
								}}</span>
								<VerdictBadge v-if="answer.verdict" :verdict="answer.verdict" />
							</li>
						</ol>
					</div>
				</div>
			</div>
		</div>

		<template v-if="data" #actions>
			<div class="flex flex-wrap items-center gap-2">
				<template v-if="step === 'skills'">
					<Button label="Cancel" @click="close" />
					<span
						class="flex-1 text-center text-sm"
						:class="skillsNoteWarn ? 'text-ink-amber-8' : 'text-ink-gray-5'"
						>{{ plural(draft.length, "skill") }} selected · pick 2–5</span
					>
					<Button
						variant="solid"
						label="Next: Questions"
						icon-right="lucide-arrow-right"
						:disabled="!draft.length"
						@click="goQuestions"
					/>
				</template>
				<template v-else-if="step === 'questions'">
					<Button icon-left="lucide-arrow-left" label="Back" @click="step = 'skills'" />
					<span class="flex-1 text-center text-sm text-ink-gray-5">
						{{ plural(questionCount, "question") }} ·
						{{ panelMinutes(formItems({ skills: draft }).length + 1) }} for panelists
					</span>
					<Button
						variant="solid"
						label="Next: Review"
						icon-right="lucide-arrow-right"
						@click="step = 'review'"
					/>
				</template>
				<template v-else-if="step === 'review'">
					<Button
						icon-left="lucide-arrow-left"
						label="Back"
						@click="step = 'questions'"
					/>
					<span class="flex-1 text-center text-sm text-ink-gray-5">{{
						formDirty ? "Unsaved changes" : "No changes"
					}}</span>
					<Button
						variant="solid"
						:label="formDirty ? 'Save and preview' : 'Preview form'"
						:loading="saving"
						:disabled="!draft.length"
						@click="saveAndPreview"
					/>
				</template>
				<template v-else-if="step === 'evaluate'">
					<Button
						v-if="previewing"
						icon-left="lucide-arrow-left"
						label="Back to review"
						@click="step = 'review'"
					/>
					<Button
						v-else-if="data.form.can_edit"
						icon-left="lucide-pencil"
						label="Edit form"
						@click="step = 'review'"
					/>
					<span
						class="flex-1 text-center text-sm"
						:class="missing && !data.blocker ? 'text-ink-red-6' : 'text-ink-gray-5'"
						>{{ evaluateNote }}</span
					>
					<Button
						v-if="section > 0"
						icon="lucide-arrow-left"
						aria-label="Previous section"
						@click="section--"
					/>
					<Button
						variant="solid"
						:label="nextLabel"
						:loading="submitting"
						:disabled="
							section >= lastSection &&
							(Boolean(data.blocker) || !data.form.skills.length)
						"
						@click="next"
					/>
				</template>
				<template v-else>
					<Button
						icon-left="lucide-pencil"
						label="Edit feedback"
						@click="step = 'evaluate'"
					/>
					<span class="flex-1 text-center text-sm text-ink-gray-5">
						{{
							nextInQueue
								? `${plural(
										queue.filter((item) => !item.submitted).length,
										"interview"
								  )} left to evaluate`
								: "You can edit it until the interview is decided"
						}}
					</span>
					<Button
						v-if="nextInQueue"
						variant="solid"
						:label="`Next: ${nextInQueue.applicant_name}`"
						icon-right="lucide-arrow-right"
						@click="current = nextInQueue.interview"
					/>
					<Button v-else variant="solid" label="Done" @click="close" />
				</template>
			</div>
		</template>
	</Dialog>
</template>
