<script setup lang="ts">
import { ref, watch } from "vue";
import { Button, Dialog, Textarea } from "frappe-ui";
import { showError } from "../../../data/notify";
import { cancelInterview, type CalendarEvent } from "../utils/api";
import DialogBody from "../../../components/DialogBody.vue";

const props = defineProps<{ event: CalendarEvent }>();
const open = defineModel<boolean>("open", { default: false });
const emit = defineEmits<{ cancelled: [] }>();

const reason = ref("");
watch(open, (isOpen) => isOpen && (reason.value = ""));

const saving = ref(false);
async function save() {
	if (!reason.value.trim()) return;
	saving.value = true;
	try {
		await cancelInterview(props.event.name, reason.value.trim());
		// The Calendar shows the toast, with Undo: this dialog closes now.
		open.value = false;
		emit("cancelled");
	} catch (error) {
		showError(error, "Could not cancel the interview");
	} finally {
		saving.value = false;
	}
}
</script>

<template>
	<Dialog v-model:open="open" title="Cancel interview" :dismissible="!saving">
		<Dialog.Description class="-mt-2 mb-3 text-p-base text-ink-gray-6">
			{{ event.applicant_name }} · {{ event.round }}.
			{{ event.invited ? "Everyone invited gets a cancellation." : "" }}
		</Dialog.Description>
		<DialogBody>
			<Textarea
				v-model="reason"
				:rows="3"
				placeholder="Why it is cancelled"
				aria-label="Reason"
			/>
		</DialogBody>

		<template #actions>
			<div class="flex justify-end gap-2">
				<Button label="Keep it" :disabled="saving" @click="open = false" />
				<Button
					variant="solid"
					theme="red"
					label="Cancel interview"
					:disabled="!reason.trim()"
					:loading="saving"
					@click="save"
				/>
			</div>
		</template>
	</Dialog>
</template>
