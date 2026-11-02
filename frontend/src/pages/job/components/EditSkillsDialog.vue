<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Button, call, Dialog, toast } from "frappe-ui";
import DialogBody from "../../../components/DialogBody.vue";
import SkillListPicker from "../../../components/jobs/SkillListPicker.vue";
import { getCall, refreshAll } from "../../../data/call";
import { GET_DESIGNATION_SKILLS, UPDATE_JOB } from "../../../data/jobForm";
import { showError } from "../../../data/notify";

const props = defineProps<{ job: string; skills: string[]; designation: string | null }>();
const open = defineModel<boolean>("open", { required: true });

const rows = ref<string[]>([]);
watch(open, (isOpen) => {
	if (isOpen) rows.value = [...props.skills];
});
const changed = computed(() => JSON.stringify(rows.value) !== JSON.stringify(props.skills));

const loadingDesignation = ref(false);
async function useDesignationSkills() {
	if (!props.designation) return;
	loadingDesignation.value = true;
	try {
		rows.value = await getCall<string[]>(GET_DESIGNATION_SKILLS, {
			designation: props.designation,
		});
	} catch (error) {
		showError(error, "Could not load the designation's skills");
	} finally {
		loadingDesignation.value = false;
	}
}

const saving = ref(false);
async function save() {
	saving.value = true;
	try {
		await call(UPDATE_JOB, {
			name: props.job,
			values: { custom_nh_required_skills: rows.value.map((skill) => ({ skill })) },
		});
		toast.success("Skills saved. Candidates are matched again in a minute.");
		open.value = false;
		refreshAll();
	} catch (error) {
		showError(error, "Could not save the skills");
	} finally {
		saving.value = false;
	}
}
</script>

<template>
	<Dialog v-model:open="open" title="Edit skills" size="xl" :dismissible="!saving">
		<Dialog.Description class="-mt-2 mb-3 text-p-base text-ink-gray-6">
			Candidates of this job are matched against these skills. Changes apply to this job
			only; the designation keeps its own skills.
		</Dialog.Description>
		<DialogBody>
			<SkillListPicker v-model="rows" />
		</DialogBody>
		<template #actions>
			<div class="flex flex-wrap items-center justify-end gap-2">
				<Button
					v-if="designation"
					class="me-auto"
					variant="ghost"
					icon-left="lucide-rotate-ccw"
					:label="`Use ${designation}'s skills`"
					:loading="loadingDesignation"
					:disabled="saving"
					@click="useDesignationSkills"
				/>
				<span class="text-sm text-ink-gray-5">{{ changed ? "Unsaved changes" : "" }}</span>
				<Button label="Cancel" :disabled="saving" @click="open = false" />
				<Button
					variant="solid"
					label="Save"
					:loading="saving"
					:disabled="!changed"
					@click="save"
				/>
			</div>
		</template>
	</Dialog>
</template>
