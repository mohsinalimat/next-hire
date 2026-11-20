<script setup lang="ts">
import { computed, watch } from "vue";
import { Checkbox, Select, TextInput } from "frappe-ui";
import LinkCombobox from "../../LinkCombobox.vue";
import SettingsField from "../../settings/SettingsField.vue";
import {
	CAMPAIGN_SOURCE,
	DocType,
	EMPLOYEE_REFERRAL_SOURCE,
	LinkDocType,
} from "../../../constants";
import type { AddTarget, StageInfo } from "../../../data/sourcing";

/**
 * Where new candidates go, at the foot of each Add candidate dialog: the job (when the
 * dialog was not opened from one), the designation, the stage to start in, the source
 * (with the referrer of a referral, or the campaign), the owner and the stage emails.
 * A new candidate starts in the job's first stage with the job's designation.
 */
const props = withDefaults(
	defineProps<{
		/** The job's stages in order. */
		stages: StageInfo[];
		/** The job's designation, the default. */
		designation?: string | null;
		/** Show the job picker: the dialog was opened without a job. */
		pickJob?: boolean;
		showSource?: boolean;
		/** The owner is assigned each new candidate: the Candidates list's Owner column. */
		showOwner?: boolean;
	}>(),
	{ designation: null, pickJob: false, showSource: true, showOwner: true }
);
const target = defineModel<AddTarget>({ required: true });

function set<K extends keyof AddTarget>(key: K, value: AddTarget[K]) {
	target.value = { ...target.value, [key]: value };
}

// The first stage, when the stage is not one of the job's (a new job was picked).
watch(
	() => props.stages.map((row) => row.stage).join("|"),
	() => {
		if (!target.value.stage || !props.stages.some((row) => row.stage === target.value.stage))
			set("stage", props.stages[0]?.stage ?? null);
	},
	{ immediate: true }
);
// The job's designation, until the user picks another.
watch(
	() => props.designation,
	(value) => set("designation", value ?? null),
	{ immediate: true }
);

const stageOptions = computed(() =>
	props.stages.map((row) => ({ label: row.stage, value: row.stage }))
);
const stage = computed(() => props.stages.find((row) => row.stage === target.value.stage));
// What "Send the stage emails" sends: the stage's candidate and team templates.
const emails = computed(() => {
	const row = stage.value;
	if (!row) return null;
	const parts = [
		row.candidate_email && `the candidate "${row.candidate_email}"`,
		row.team_email && `the stage team "${row.team_email}"`,
	].filter(Boolean);
	return parts.length ? parts.join(" and ") : null;
});
const OPEN_JOBS = JSON.stringify([["status", "=", "Open"]]);
</script>

<template>
	<div class="flex flex-col gap-3">
		<div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
			<SettingsField v-if="pickJob" label="Job" required>
				<LinkCombobox
					:model-value="target.job"
					:doctype="DocType.JOB_OPENING"
					:filters="OPEN_JOBS"
					required
					placeholder="Pick an open job"
					@update:model-value="(value: string | null) => set('job', value)"
				/>
			</SettingsField>
			<SettingsField label="Designation">
				<LinkCombobox
					:model-value="target.designation"
					:doctype="LinkDocType.DESIGNATION"
					placeholder="The job's designation"
					@update:model-value="(value: string | null) => set('designation', value)"
				/>
			</SettingsField>
			<SettingsField label="Add to stage">
				<Select
					:model-value="target.stage ?? undefined"
					:options="stageOptions"
					:placeholder="
						stages.length
							? `First stage (${stages[0].stage})`
							: 'The job has no stages'
					"
					:disabled="!stages.length"
					@update:model-value="(value) => set('stage', (value as string) ?? null)"
				/>
			</SettingsField>
			<SettingsField
				v-if="showSource"
				label="Source"
				description="Where the candidate came from: the Dashboard's sources count it"
			>
				<LinkCombobox
					:model-value="target.source"
					:doctype="LinkDocType.JOB_APPLICANT_SOURCE"
					placeholder="Not set"
					@update:model-value="(value: string | null) => set('source', value)"
				/>
			</SettingsField>
			<SettingsField
				v-if="showSource && target.source === EMPLOYEE_REFERRAL_SOURCE"
				label="Referred by"
				description="The employee who referred them (Source Name)"
			>
				<LinkCombobox
					:model-value="target.sourceName"
					:doctype="LinkDocType.EMPLOYEE"
					placeholder="Pick the employee"
					@update:model-value="(value: string | null) => set('sourceName', value)"
				/>
			</SettingsField>
			<SettingsField
				v-if="showSource && target.source === CAMPAIGN_SOURCE"
				label="Campaign"
				description="The campaign they came from, such as a job fair"
			>
				<TextInput
					:model-value="target.campaign ?? ''"
					@update:model-value="(value: string) => set('campaign', value || null)"
				/>
			</SettingsField>
			<SettingsField
				v-if="showOwner"
				label="Owner"
				description="The recruiter who handles them: assigned, and shown as Owner on Candidates"
			>
				<LinkCombobox
					:model-value="target.owner"
					:doctype="LinkDocType.USER"
					hiring-first
					placeholder="Nobody"
					@update:model-value="(value: string | null) => set('owner', value)"
				/>
			</SettingsField>
		</div>
		<label class="flex items-start gap-2 text-p-base text-ink-gray-8">
			<Checkbox
				class="mt-0.5"
				:model-value="target.sendEmails && Boolean(emails)"
				:disabled="!emails"
				@update:model-value="(value) => set('sendEmails', Boolean(value))"
			/>
			<span class="flex flex-col">
				<span>{{
					stage ? `Send the ${stage.stage} stage emails` : "Send the stage emails"
				}}</span>
				<span class="text-p-sm text-ink-gray-5">
					{{
						emails
							? `Emails ${emails}, as when anyone enters this stage.`
							: "This stage sends no emails. Set them on the job's Stages."
					}}
				</span>
			</span>
		</label>
	</div>
</template>
