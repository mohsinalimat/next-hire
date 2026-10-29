<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { call, Dialog, Textarea, TextInput, toast } from "frappe-ui";
import { DocType } from "../constants";
import { textToHtml } from "../data/format";
import { showError } from "../data/notify";
import DialogBody from "./DialogBody.vue";

const props = defineProps<{
	/** The Job Applicant: the email is linked to it, so it shows in the activity. */
	applicant: string;
	applicantName: string;
	email: string;
	/** The subject it starts with. */
	defaultSubject?: string;
	/**
	 * A reply: who it goes to and is copied to (editable), and the email it answers,
	 * so it is threaded with it, as Desk's Reply and Reply all do.
	 */
	reply?: { to: string; cc: string; inReplyTo: string } | null;
}>();
const emit = defineEmits<{ sent: [] }>();
const open = defineModel<boolean>("open", { default: false });

const to = ref("");
const cc = ref("");
const subject = ref("");
const body = ref("");
watch(open, (isOpen) => {
	if (!isOpen) return;
	to.value = props.reply?.to ?? props.email;
	cc.value = props.reply?.cc ?? "";
	subject.value = props.defaultSubject ?? "";
	body.value = "";
});

const ready = computed(() =>
	Boolean(to.value.trim() && subject.value.trim() && body.value.trim())
);

async function send({ close }: { close: () => void }) {
	if (!ready.value) return;
	try {
		await call("frappe.core.doctype.communication.email.make", {
			doctype: DocType.JOB_APPLICANT,
			name: props.applicant,
			recipients: to.value.trim(),
			cc: cc.value.trim() || undefined,
			subject: subject.value.trim(),
			content: textToHtml(body.value.trim()),
			send_email: 1,
			in_reply_to: props.reply?.inReplyTo,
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
	<Dialog
		v-model:open="open"
		:title="reply ? 'Reply' : 'Send email'"
		:actions="actions"
		size="xl"
	>
		<Dialog.Description class="-mt-2 mb-4 text-p-base text-ink-gray-6">
			{{ reply ? "Replying in the thread with" : "To" }} {{ applicantName }}. The email shows
			in their activity.
		</Dialog.Description>
		<DialogBody>
			<div class="flex flex-col gap-3">
				<TextInput
					v-model="to"
					label="To"
					placeholder="Email addresses, separated by commas"
				/>
				<TextInput
					v-model="cc"
					label="Cc"
					placeholder="Email addresses, separated by commas"
				/>
				<TextInput v-model="subject" label="Subject" placeholder="Subject" />
				<Textarea
					v-model="body"
					label="Message"
					placeholder="Write your message"
					:rows="8"
				/>
			</div>
		</DialogBody>
	</Dialog>
</template>
