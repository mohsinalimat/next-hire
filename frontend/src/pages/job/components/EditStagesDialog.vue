<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Button, call, Dialog, toast } from "frappe-ui";
import DialogBody from "../../../components/DialogBody.vue";
import StagesEditor, { stagesError } from "../../../components/jobs/StagesEditor.vue";
import { refreshAll } from "../../../data/call";
import { showError } from "../../../data/notify";
import type { StageRow } from "../../../data/jobForm";
import type { JobStage } from "../utils/api";

// The Hiring plan's Edit stages: the job form's stage editor (`StagesEditor`), with the
// candidates in each stage now. Saved as the job form saves its Stages tab
// (`jobs.update_job`), so the job's validation applies.
const props = defineProps<{ job: string; stages: JobStage[] }>();
const open = defineModel<boolean>("open", { required: true });

/** The stage's own columns, without the counts. */
function stageRow(stage: JobStage | StageRow): StageRow {
	return {
		stage: stage.stage,
		time_limit: stage.time_limit,
		interview_type: stage.interview_type,
		team: stage.team,
		candidate_email_template: stage.candidate_email_template,
		team_email_template: stage.team_email_template,
	};
}

const rows = ref<StageRow[]>([]);
// Mounted again each time it opens, so an earlier selection or removal does not stay.
const editorKey = ref(0);
watch(open, (isOpen) => {
	if (!isOpen) return;
	rows.value = props.stages.map(stageRow);
	editorKey.value++;
});

const counts = computed(() =>
	Object.fromEntries(props.stages.map((stage) => [stage.stage, stage.candidates]))
);
const overdue = computed(() =>
	Object.fromEntries(props.stages.map((stage) => [stage.stage, stage.overdue]))
);
const snapshot = (list: (JobStage | StageRow)[]) => JSON.stringify(list.map(stageRow));
const changed = computed(() => snapshot(rows.value) !== snapshot(props.stages));
const error = computed(() => stagesError(rows.value));
const ready = computed(
	() => rows.value.length > 0 && rows.value.every((row) => row.stage) && !error.value
);

const saving = ref(false);

const confirmingDiscard = ref(false);
watch(open, () => (confirmingDiscard.value = false));
function requestClose() {
	if (saving.value) return;
	if (changed.value) confirmingDiscard.value = true;
	else open.value = false;
}
function discard() {
	confirmingDiscard.value = false;
	open.value = false;
}

async function save() {
	saving.value = true;
	try {
		await call("next_hire.api.jobs.update_job", {
			name: props.job,
			values: { custom_nh_stages: rows.value.map(stageRow) },
		});
		toast.success("Stages saved");
		open.value = false;
		refreshAll();
	} catch (error) {
		showError(error, "Could not save the stages");
	} finally {
		saving.value = false;
	}
}
</script>

<template>
	<Dialog
		:open="open"
		title="Edit stages"
		size="4xl"
		:dismissible="!saving"
		@update:open="(isOpen: boolean) => (isOpen ? (open = true) : requestClose())"
	>
		<Dialog.Description class="-mt-2 mb-3 text-p-base text-ink-gray-6">
			Reorder, add or remove stages and set their time limits. Changes apply to this job
			only.
		</Dialog.Description>
		<DialogBody>
			<StagesEditor :key="editorKey" v-model="rows" :counts="counts" :overdue="overdue" />
		</DialogBody>
		<template #actions>
			<div v-if="confirmingDiscard" class="flex flex-wrap items-center justify-end gap-2">
				<span class="me-auto text-sm text-ink-gray-7">Discard changes?</span>
				<Button label="Keep editing" @click="confirmingDiscard = false" />
				<Button variant="solid" theme="red" label="Discard" @click="discard" />
			</div>
			<div v-else class="flex flex-wrap items-center justify-end gap-2">
				<span
					class="me-auto text-sm"
					:class="error ? 'text-ink-red-6' : 'text-ink-gray-6'"
					aria-live="polite"
					>{{ error || (changed ? "Unsaved changes" : "") }}</span
				>
				<Button label="Cancel" :disabled="saving" @click="requestClose" />
				<Button
					variant="solid"
					label="Save"
					:loading="saving"
					:disabled="!changed || !ready"
					@click="save"
				/>
			</div>
		</template>
	</Dialog>
</template>
