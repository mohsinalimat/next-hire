<script setup lang="ts">
import LinkCombobox from "../LinkCombobox.vue";
import TeamPicker from "./TeamPicker.vue";
import BookingPanelNote from "../BookingPanelNote.vue";
import { EMAIL_TEMPLATE } from "../../constants";
import type { StageRow } from "../../data/jobForm";

const props = defineProps<{ row: StageRow; index: number; disabled?: boolean }>();
const emit = defineEmits<{ update: [patch: Partial<StageRow>] }>();

const LABEL = "flex min-w-0 flex-col gap-1.5";
const CAPTION = "text-xs text-ink-gray-5";
</script>

<template>
	<div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
		<!-- A div, not a label: the picker holds several controls, and a label sends every
		     click inside it to the first one. -->
		<div :class="LABEL" class="sm:col-span-2">
			<span :class="CAPTION">Team</span>
			<TeamPicker
				:model-value="props.row.team"
				:disabled="props.disabled"
				:label="`the team of stage ${props.index + 1}`"
				@update:model-value="(team) => emit('update', { team })"
			/>
		</div>
		<label :class="LABEL">
			<span :class="CAPTION">Candidate email</span>
			<LinkCombobox
				:model-value="props.row.candidate_email_template"
				:doctype="EMAIL_TEMPLATE"
				placeholder="No candidate email"
				:disabled="props.disabled"
				@update:model-value="
					(value) => emit('update', { candidate_email_template: value })
				"
			/>
		</label>
		<label :class="LABEL">
			<span :class="CAPTION">Team email</span>
			<LinkCombobox
				:model-value="props.row.team_email_template"
				:doctype="EMAIL_TEMPLATE"
				placeholder="No team email"
				:disabled="props.disabled"
				@update:model-value="(value) => emit('update', { team_email_template: value })"
			/>
		</label>
		<BookingPanelNote
			v-if="props.row.interview_type"
			class="sm:col-span-2"
			:interview-type="props.row.interview_type"
		/>
	</div>
</template>
