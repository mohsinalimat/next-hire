<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Button, call, Dialog, Spinner, toast } from "frappe-ui";
import FormSkillsStep from "./FormSkillsStep.vue";
import FormQuestionsStep from "./FormQuestionsStep.vue";
import FormReviewStep from "./FormReviewStep.vue";
import { refreshAll, useCachedCall } from "../../data/call";
import { plural } from "../../data/format";
import { showError } from "../../data/notify";
import {
	EVALUATION_API,
	formItems,
	panelMinutes,
	type EvaluationForm,
	type FormSkill,
} from "../../data/evaluationForm";

/**
 * Set up an Interview Type's evaluation form on its own: the Evaluate modal's steps 1
 * to 3 (Skills, Questions, Review), then Save. For users who may edit the type, from
 * the candidate's Evaluation tab and from Setup, Interview Types, so the form can be
 * made without a seat on a panel or an interview to evaluate.
 */
const props = defineProps<{ interviewType: string | null }>();
const open = defineModel<boolean>("open", { default: false });
const emit = defineEmits<{ saved: [interviewType: string] }>();

type Step = "skills" | "questions" | "review";
const STEPS: { step: Step; label: string }[] = [
	{ step: "skills", label: "Skills" },
	{ step: "questions", label: "Questions" },
	{ step: "review", label: "Review" },
];

const form = useCachedCall<EvaluationForm>(
	EVALUATION_API + "get_form",
	() => ({ interview_type: props.interviewType }),
	() => open.value && Boolean(props.interviewType)
);

const step = ref<Step>("skills");
const draft = ref<FormSkill[]>([]);
const noteOnNo = ref(true);
const focusSkill = ref<string | null>(null);

// Each opening starts from the saved form: on Review when it has skills, else Skills.
watch(
	() => (open.value ? form.data : null),
	(loaded) => {
		if (!loaded) return;
		draft.value = loaded.skills.map((row) => ({ ...row, questions: [...row.questions] }));
		noteOnNo.value = loaded.note_on_no;
		step.value = loaded.skills.length ? "review" : "skills";
	},
	{ immediate: true }
);

const stepIndex = computed(() => STEPS.findIndex((row) => row.step === step.value));
const questionCount = computed(() =>
	draft.value.reduce((sum, row) => sum + row.questions.length, 0)
);
const skillsNoteWarn = computed(() => draft.value.length < 2 || draft.value.length > 5);
function formKey(skills: FormSkill[], note: boolean) {
	return JSON.stringify([
		skills.map((row) => [row.skill, row.questions.map((q) => q.question)]),
		note,
	]);
}
const dirty = computed(
	() =>
		Boolean(form.data) &&
		formKey(draft.value, noteOnNo.value) !== formKey(form.data!.skills, form.data!.note_on_no)
);

function goQuestions() {
	focusSkill.value = draft.value[0]?.skill ?? null;
	step.value = "questions";
}
function editSkill(skill: string) {
	focusSkill.value = skill;
	step.value = "questions";
}

const saving = ref(false);
async function save() {
	if (!props.interviewType) return;
	saving.value = true;
	try {
		await call(EVALUATION_API + "save_form", {
			interview_type: props.interviewType,
			skills: JSON.stringify(draft.value.map((row) => row.skill)),
			questions: JSON.stringify(
				draft.value.flatMap((row) =>
					row.questions.map((item) => ({ question: item.question, skill: row.skill }))
				)
			),
			note_on_no: noteOnNo.value ? 1 : 0,
		});
		toast.success("Evaluation form saved");
		emit("saved", props.interviewType);
		open.value = false;
		refreshAll();
	} catch (error) {
		showError(error, "Could not save the form");
	} finally {
		saving.value = false;
	}
}
</script>

<template>
	<Dialog
		v-model:open="open"
		title="Set up the evaluation form"
		size="4xl"
		:dismissible="!saving"
	>
		<Dialog.Description class="-mt-2 mb-3 text-p-base text-ink-gray-6">
			{{ interviewType }} · panelists fill this after each interview of this type
		</Dialog.Description>

		<ol class="mb-4 flex items-center gap-2" aria-label="Steps">
			<template v-for="(row, index) in STEPS" :key="row.step">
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
				v-if="form.pending || (open && !form.data && !form.error)"
				class="flex h-64 items-center justify-center"
			>
				<Spinner class="size-5 text-ink-gray-5" aria-label="Loading the form" />
			</div>
			<p v-else-if="!form.data" class="py-10 text-center text-ink-gray-6">
				{{ form.error?.message ?? "Could not load the form." }}
			</p>
			<template v-else>
				<FormSkillsStep v-if="step === 'skills'" v-model="draft" />
				<FormQuestionsStep
					v-else-if="step === 'questions'"
					v-model="draft"
					v-model:skill="focusSkill"
					:can-add="form.data.can_add_questions"
				/>
				<FormReviewStep
					v-else
					v-model="draft"
					v-model:note-on-no="noteOnNo"
					@edit="editSkill"
				/>
			</template>
		</div>

		<template v-if="form.data" #actions>
			<div class="flex flex-wrap items-center gap-2">
				<template v-if="step === 'skills'">
					<Button label="Cancel" @click="open = false" />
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
				<template v-else>
					<Button
						icon-left="lucide-arrow-left"
						label="Back"
						@click="step = 'questions'"
					/>
					<span class="flex-1 text-center text-sm text-ink-gray-5">{{
						dirty ? "Unsaved changes" : "No changes"
					}}</span>
					<Button
						variant="solid"
						label="Save form"
						:loading="saving"
						:disabled="!draft.length || !dirty"
						@click="save"
					/>
				</template>
			</div>
		</template>
	</Dialog>
</template>
