<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Button, call, Dialog, Select, TextInput, toast } from "frappe-ui";
import DialogBody from "../../../components/DialogBody.vue";
import LinkCombobox from "../../../components/LinkCombobox.vue";
import SettingsField from "../../../components/settings/SettingsField.vue";
import { INTERVIEW_TYPE } from "../../../constants";
import { refreshAll } from "../../../data/call";
import { plural } from "../../../data/format";
import { showError } from "../../../data/notify";
import { TIME_LIMITS, timeLimitLabel, type JobStage } from "../utils/api";

// Edit one stage of a job from the Hiring plan: its time limit and its interview.
// Reordering, adding and removing stages stays in the job form's Stages tab.
const props = defineProps<{
	job: string;
	stage: JobStage | null;
	/** The stage's place in the job, and how many stages the job has. */
	position: number;
	total: number;
}>();
const open = defineModel<boolean>("open", { required: true });

// The board's presets; any other number of days is Custom.
const PRESETS = TIME_LIMITS;
const CUSTOM = "custom";
const limitOptions = [
	...PRESETS.map((days) => ({ label: timeLimitLabel(days), value: String(days) })),
	{ label: "Custom", value: CUSTOM },
];

const choice = ref("0");
const customDays = ref("");
const interviewType = ref<string | null>(null);
watch(
	() => [open.value, props.stage] as const,
	([isOpen, stage]) => {
		if (!isOpen || !stage) return;
		const days = stage.time_limit ?? 0;
		choice.value = PRESETS.includes(days) ? String(days) : CUSTOM;
		customDays.value = PRESETS.includes(days) ? "" : String(days);
		interviewType.value = stage.interview_type;
	},
	{ immediate: true }
);

const days = computed(() =>
	choice.value === CUSTOM ? Number(customDays.value) : Number(choice.value)
);
// A custom limit is a whole number of days, 1 or more; anything else is said, not changed.
const limitError = computed(() =>
	choice.value === CUSTOM && !(Number.isInteger(days.value) && days.value > 0)
		? "Enter a whole number of days, 1 or more."
		: ""
);
const valid = computed(() => !limitError.value);

const saving = ref(false);
async function save() {
	if (!props.stage || !valid.value) return;
	saving.value = true;
	try {
		await call("next_hire.api.jobs.update_job_stage", {
			name: props.job,
			stage: props.stage.stage,
			time_limit: days.value || null,
			interview_type: interviewType.value,
		});
		toast.success(`${props.stage.stage} saved`);
		open.value = false;
		refreshAll();
	} catch (error) {
		showError(error, "Could not save the stage");
	} finally {
		saving.value = false;
	}
}
</script>

<template>
	<Dialog
		v-model:open="open"
		:title="stage ? stage.stage : 'Edit stage'"
		size="md"
		:dismissible="!saving"
	>
		<Dialog.Description v-if="stage" class="-mt-2 mb-3 text-p-base text-ink-gray-6">
			Stage {{ position }} of {{ total }} ·
			{{ plural(stage.candidates ?? 0, "candidate") }} in this stage
		</Dialog.Description>
		<DialogBody>
			<div class="flex flex-col gap-4">
				<SettingsField
					label="Time limit"
					description="Candidates who stay longer are flagged as overdue. With a reminder template on the job, the stage's team gets one reminder per candidate."
				>
					<div class="flex flex-wrap items-center gap-2">
						<Select
							v-model="choice"
							:options="limitOptions"
							class="w-40"
							aria-label="Time limit"
						/>
						<TextInput
							v-if="choice === CUSTOM"
							v-model="customDays"
							type="number"
							min="1"
							step="1"
							class="w-24"
							placeholder="Days"
							aria-label="Time limit in days"
							:aria-invalid="Boolean(limitError) && customDays !== ''"
						>
							<template #suffix>
								<span class="text-sm text-ink-gray-5">days</span>
							</template>
						</TextInput>
					</div>
					<span
						v-if="limitError && customDays !== ''"
						role="alert"
						class="text-p-sm text-ink-red-6"
					>
						{{ limitError }}
					</span>
				</SettingsField>
				<SettingsField
					label="Interview"
					description="Entering the stage creates an interview of this type, with its evaluation form."
				>
					<LinkCombobox
						v-model="interviewType"
						:doctype="INTERVIEW_TYPE"
						placeholder="No interview"
						aria-label="Interview type"
					/>
				</SettingsField>
			</div>
		</DialogBody>
		<template #actions>
			<div class="flex justify-end gap-2">
				<Button label="Cancel" :disabled="saving" @click="open = false" />
				<Button
					variant="solid"
					label="Save"
					:loading="saving"
					:disabled="!valid"
					@click="save"
				/>
			</div>
		</template>
	</Dialog>
</template>
