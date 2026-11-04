<script setup lang="ts">
import { computed, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { Badge, Button, Dialog, Spinner, TextInput, toast } from "frappe-ui";
import AddTargetFields from "./AddTargetFields.vue";
import SettingsField from "../../settings/SettingsField.vue";
import { candidateRoute } from "../../../data/candidates";
import { showError } from "../../../data/notify";
import {
	RESUME_TYPES,
	addInBatches,
	parseResume,
	uploadPrivate,
	useAddContext,
	newTarget,
	type AddTarget,
	type ParsedResume,
} from "../../../data/sourcing";

/**
 * Add one candidate (the design's "Add candidate · Resume auto-filled"). A resume
 * dropped first fills the form: its fields are marked, and guesses ask to be checked.
 * "Save and add another" keeps the stage, source and owner for the next one.
 */
const props = defineProps<{ job: string | null; stage?: string | null }>();
const open = defineModel<boolean>("open", { default: false });
const emit = defineEmits<{ added: [] }>();
const router = useRouter();

type Field = "first_name" | "last_name" | "email" | "phone" | "current_title" | "current_company";
const FIELDS: {
	key: Field;
	label: string;
	type?: "text" | "email" | "tel";
	required?: boolean;
}[] = [
	{ key: "first_name", label: "First name", required: true },
	{ key: "last_name", label: "Last name" },
	{ key: "email", label: "Email", type: "email", required: true },
	{ key: "phone", label: "Phone", type: "tel" },
	{ key: "current_title", label: "Current title" },
	{ key: "current_company", label: "Current company" },
];

const values = reactive<Record<Field, string>>(blankValues());
const target = ref<AddTarget>(blankTarget());
const context = useAddContext(() => target.value.job);

function blankValues(): Record<Field, string> {
	return Object.fromEntries(FIELDS.map((field) => [field.key, ""])) as Record<Field, string>;
}
function blankTarget(): AddTarget {
	return newTarget(props.job, props.stage ?? null);
}

// The resume: its file, the upload and reading state, and what it filled.
const resumeUrl = ref<string | null>(null);
const resumeName = ref("");
const reading = ref(false);
const parsed = ref<ParsedResume | null>(null);
const filled = ref(new Set<Field>());

function reset(keepTarget = false) {
	Object.assign(values, blankValues());
	resumeUrl.value = null;
	resumeName.value = "";
	parsed.value = null;
	filled.value = new Set();
	if (!keepTarget) target.value = blankTarget();
}
watch(open, (isOpen) => isOpen && reset());

const fileInput = ref<HTMLInputElement | null>(null);
async function pickResume(event: Event) {
	const file = (event.target as HTMLInputElement).files?.[0];
	(event.target as HTMLInputElement).value = "";
	if (file) await readResume(file);
}
function dropResume(event: DragEvent) {
	const file = event.dataTransfer?.files?.[0];
	if (file) readResume(file);
}
async function readResume(file: File) {
	reading.value = true;
	resumeName.value = file.name;
	try {
		resumeUrl.value = await uploadPrivate(file);
		const result = await parseResume(resumeUrl.value, target.value.job);
		parsed.value = result;
		const next = new Set<Field>();
		for (const field of FIELDS) {
			const value = result.values[field.key];
			// A field typed in before stays as typed.
			if (value && !values[field.key]) {
				values[field.key] = value;
				next.add(field.key);
			}
		}
		filled.value = next;
	} catch (error) {
		showError(error, "Could not read the resume");
		resumeUrl.value = null;
		resumeName.value = "";
	} finally {
		reading.value = false;
	}
}
function removeResume() {
	resumeUrl.value = null;
	resumeName.value = "";
	parsed.value = null;
	filled.value = new Set();
}

function note(field: Field): string | undefined {
	if (!filled.value.has(field)) return undefined;
	return parsed.value?.check.includes(field)
		? "From the resume · check this"
		: "From the resume";
}

const duplicate = computed(() => parsed.value?.duplicate ?? null);

const SKILLS_SHOWN = 20;
/**
 * "Early match for <job>": the share of the job's required skills the resume names,
 * as the skills match scores it after the add. The AI assessment (when on) comes later.
 */
const earlyMatch = computed(() => {
	const required = context.data?.required_skills ?? [];
	if (!parsed.value?.readable || !required.length) return null;
	const found = new Set(parsed.value.skills.map((skill) => skill.toLowerCase()));
	const matched = required.filter((skill) => found.has(skill.toLowerCase())).length;
	return {
		percent: Math.round((100 * matched) / required.length),
		matched,
		total: required.length,
	};
});
const valid = computed(
	() =>
		Boolean(values.first_name.trim() && /\S+@\S+\.\S+/.test(values.email.trim())) &&
		Boolean(target.value.job) &&
		context.data?.open !== false
);

const saving = ref<"close" | "another" | null>(null);
async function save(another: boolean) {
	if (!valid.value || !target.value.job) return;
	saving.value = another ? "another" : "close";
	try {
		const result = await addInBatches(target.value, [
			{
				...Object.fromEntries(
					FIELDS.map((field) => [field.key, values[field.key].trim()])
				),
				email: values.email.trim(),
				resume_url: resumeUrl.value,
			},
		]);
		if (result.failed.length) {
			showError(result.failed[0].error, "Could not add the candidate");
			return;
		}
		if (result.skipped.length) {
			showError(`${values.email} is already in this job.`, "Not added");
			return;
		}
		const added = result.added[0];
		toast.success(`${added.applicant_name} added`, {
			description: target.value.stage ? `To ${target.value.stage}` : undefined,
			action: {
				label: "Open",
				onClick: () => router.push(candidateRoute(added.name)),
			},
		});
		emit("added");
		if (another) reset(true);
		else open.value = false;
	} catch (error) {
		showError(error, "Could not add the candidate");
	} finally {
		saving.value = null;
	}
}
</script>

<template>
	<Dialog
		v-model:open="open"
		title="Add candidate"
		size="2xl"
		:dismissible="!saving && !reading"
	>
		<Dialog.Description class="-mt-2 mb-3 text-p-base text-ink-gray-6">
			{{ context.data?.title ? `${context.data.title} · ` : "" }}Upload a resume to fill this
			in, or type it in.
		</Dialog.Description>

		<div
			class="-mx-4 max-h-[min(40rem,calc(100dvh-16rem))] overflow-y-auto px-4 sm:-mx-6 sm:px-6"
		>
			<div class="flex flex-col gap-4">
				<div
					v-if="!resumeUrl && !reading"
					class="flex flex-col items-center gap-2 rounded-4 border border-dashed border-outline-gray-3 px-4 py-6 text-center"
					@dragover.prevent
					@drop.prevent="dropResume"
				>
					<span class="lucide-file-text size-5 text-ink-gray-5" aria-hidden="true" />
					<span class="text-base text-ink-gray-9">Start with the resume</span>
					<span class="text-p-sm text-ink-gray-6"
						>Drop a PDF or DOCX here to fill the details</span
					>
					<Button
						icon-left="lucide-upload"
						label="Upload resume"
						@click="fileInput?.click()"
					/>
					<input
						ref="fileInput"
						type="file"
						class="hidden"
						:accept="RESUME_TYPES"
						@change="pickResume"
					/>
				</div>
				<div
					v-else
					class="flex items-center gap-3 rounded-4 border border-outline-gray-2 px-3 py-2.5"
				>
					<Spinner v-if="reading" class="size-4 text-ink-gray-5" />
					<span
						v-else
						class="lucide-file-check size-4 text-ink-green-7"
						aria-hidden="true"
					/>
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="truncate text-base text-ink-gray-9">{{ resumeName }}</span>
						<span class="text-sm text-ink-gray-5">
							{{
								reading
									? "Reading the resume…"
									: parsed && !parsed.readable
									? "Could not read text from this file. It is attached; fill the details in."
									: `Filled ${filled.size} fields from the resume${
											parsed?.check.some((field) =>
												filled.has(field as Field)
											)
												? " · check the marked ones"
												: ""
									  }`
							}}
						</span>
					</span>
					<Button
						v-if="!reading && resumeUrl"
						variant="ghost"
						icon-left="lucide-external-link"
						label="Preview"
						:href="resumeUrl"
					/>
					<Button
						v-if="!reading"
						variant="ghost"
						icon="lucide-x"
						aria-label="Remove the resume"
						@click="removeResume"
					/>
				</div>

				<p
					v-if="duplicate?.in_job"
					class="rounded-4 bg-surface-amber-1 px-3 py-2 text-p-sm text-ink-amber-8"
				>
					{{ duplicate.in_job.applicant_name }} is already in this job ({{
						duplicate.in_job.stage
					}}).
				</p>
				<p
					v-else-if="duplicate?.elsewhere.length"
					class="rounded-4 bg-surface-gray-1 px-3 py-2 text-p-sm text-ink-gray-7"
				>
					Applied before for {{ duplicate.elsewhere.join(", ") }}.
				</p>

				<div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
					<SettingsField
						v-for="field in FIELDS"
						:key="field.key"
						:label="field.label"
						:required="field.required"
						:description="note(field.key)"
					>
						<TextInput v-model="values[field.key]" :type="field.type ?? 'text'" />
					</SettingsField>
				</div>

				<p
					v-if="parsed?.flags.length"
					class="flex items-start gap-2 rounded-4 bg-surface-red-1 px-2.5 py-2 text-sm text-ink-red-6"
				>
					<span
						class="lucide-triangle-alert mt-0.5 size-3.5 shrink-0"
						aria-hidden="true"
					/>
					<span>
						This resume has
						{{
							parsed.flags.some((f) => f.kind === "hidden")
								? "hidden text"
								: "words aimed at an AI"
						}}. It is left out of the skills, and the candidate is marked once added.
					</span>
				</p>
				<div v-if="parsed?.skills.length" class="flex flex-col gap-1.5">
					<span class="text-sm text-ink-gray-7">Skills found in the resume</span>
					<span class="flex flex-wrap gap-1">
						<Badge
							v-for="skill in parsed.skills.slice(0, SKILLS_SHOWN)"
							:key="skill"
							:label="skill"
						/>
						<Badge
							v-if="parsed.skills.length > SKILLS_SHOWN"
							:label="`+${parsed.skills.length - SKILLS_SHOWN} more`"
						/>
					</span>
				</div>
				<p
					v-if="earlyMatch && context.data"
					class="flex items-center gap-2 rounded-4 bg-surface-green-1 px-2.5 py-2 text-sm text-ink-gray-8"
				>
					<span
						class="lucide-trending-up size-3.5 shrink-0 text-ink-green-7"
						aria-hidden="true"
					/>
					<span>
						Early match for {{ context.data.title }}:
						<span class="font-medium text-ink-green-7">{{ earlyMatch.percent }}%</span>
						· {{ earlyMatch.matched }} of {{ earlyMatch.total }} required skills found
					</span>
				</p>

				<AddTargetFields
					v-model="target"
					:stages="context.data?.stages ?? []"
					:designation="context.data?.designation ?? null"
					:pick-job="!job"
				/>
				<p v-if="context.data && !context.data.open" class="text-p-sm text-ink-red-6">
					This job is not open, so it takes no candidates.
				</p>
			</div>
		</div>

		<template #actions>
			<div class="flex flex-wrap justify-end gap-2">
				<Button label="Cancel" :disabled="Boolean(saving)" @click="open = false" />
				<Button
					label="Save and add another"
					:disabled="!valid || reading || Boolean(saving)"
					:loading="saving === 'another'"
					@click="save(true)"
				/>
				<Button
					variant="solid"
					label="Add candidate"
					:disabled="!valid || reading || Boolean(saving)"
					:loading="saving === 'close'"
					@click="save(false)"
				/>
			</div>
		</template>
	</Dialog>
</template>
