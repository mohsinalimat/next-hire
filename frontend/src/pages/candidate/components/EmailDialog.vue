<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { call, Dialog, Textarea, TextInput, toast } from "frappe-ui";
import { DocType } from "../../../constants";
import { showError } from "../../../data/notify";
import { textToHtml, type Candidate } from "../utils/api";

const props = defineProps<{ candidate: Candidate }>();
const emit = defineEmits<{ sent: [] }>();
const open = defineModel<boolean>("open", { default: false });

const subject = ref("");
const body = ref("");
watch(open, (isOpen) => {
	if (!isOpen) return;
	subject.value = props.candidate.job ? `Your application for ${props.candidate.job.title}` : "";
	body.value = "";
});

const ready = computed(() => Boolean(subject.value.trim() && body.value.trim()));

/**
 * Sends through the standard Frappe email API. It checks the email permission on
 * the candidate, queues the email, and links it to the candidate as a Communication,
 * so it shows in the activity and in Desk.
 */
async function send({ close }: { close: () => void }) {
	if (!ready.value) return;
	try {
		await call("frappe.core.doctype.communication.email.make", {
			doctype: DocType.JOB_APPLICANT,
			name: props.candidate.name,
			recipients: props.candidate.email_id,
			subject: subject.value.trim(),
			content: textToHtml(body.value.trim()),
			send_email: 1,
		});
		toast.success("Email queued to send");
		emit("sent");
		close();
	} catch (error) {
		showError(error, "Could not send the email");
	}
}

const actions = computed(() => [
	{ label: "Send", variant: "solid" as const, disabled: !ready.value, onClick: send },
]);
</script>

<template>
	<Dialog v-model:open="open" title="Send email" :actions="actions" size="xl">
		<!-- Dialog drops its message prop when the body has content, so the recipient is here. -->
		<Dialog.Description class="-mt-2 mb-4 text-p-base text-ink-gray-6">
			To {{ candidate.applicant_name }} &lt;{{ candidate.email_id }}&gt;
		</Dialog.Description>
		<div class="flex flex-col gap-3">
			<TextInput v-model="subject" label="Subject" placeholder="Subject" />
			<Textarea v-model="body" label="Message" placeholder="Write your message" :rows="8" />
		</div>
	</Dialog>
</template>
