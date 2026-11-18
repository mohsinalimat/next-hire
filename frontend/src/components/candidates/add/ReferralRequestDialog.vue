<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Button, call, Dialog, Textarea, toast } from "frappe-ui";
import LinkMultiSelect from "../../LinkMultiSelect.vue";
import SettingsField from "../../settings/SettingsField.vue";
import { LinkDocType } from "../../../constants";
import { useCachedCall } from "../../../data/call";
import { plural } from "../../../data/format";
import { showError } from "../../../data/notify";
import { SOURCING_API, type AddContext } from "../../../data/sourcing";

/**
 * Ask the team for referrals (the design's "Ask the team for referrals"): email the
 * picked teams and people the message with each person's own referral link, so the
 * careers site credits whoever referred. Slack comes in a later version.
 */
const props = defineProps<{ context: AddContext }>();
const open = defineModel<boolean>("open", { default: false });

const departments = ref<string[]>([]);
const employees = ref<string[]>([]);
const message = ref("");
function defaultMessage() {
	return `Hi team, we are hiring for ${props.context.title}. Know someone who would be a great fit? Refer them through your link below.`;
}
watch(open, (isOpen) => {
	if (!isOpen) return;
	departments.value = [];
	employees.value = [];
	message.value = defaultMessage();
});

// The number of people the request reaches, again after each pick.
const audience = useCachedCall<{ count: number; no_email: string[] }>(
	SOURCING_API + "count_referral_recipients",
	() => ({
		job: props.context.job,
		departments: JSON.stringify(departments.value),
		employees: JSON.stringify(employees.value),
	}),
	() => open.value && (departments.value.length > 0 || employees.value.length > 0)
);
const count = computed(() =>
	departments.value.length || employees.value.length ? audience.data?.count ?? 0 : 0
);

const sending = ref(false);
async function send() {
	sending.value = true;
	try {
		const result = await call<{ sent: number; skipped: string[] }>(
			SOURCING_API + "send_referral_request",
			{
				job: props.context.job,
				message: message.value,
				departments: JSON.stringify(departments.value),
				employees: JSON.stringify(employees.value),
			}
		);
		toast.success(`Referral request sent to ${plural(result.sent, "person", "people")}`, {
			description: result.skipped.length
				? `${plural(
						result.skipped.length,
						"person",
						"people"
				  )} asked in the last day were skipped`
				: "By email",
		});
		open.value = false;
	} catch (error) {
		showError(error, "Could not send the request");
	} finally {
		sending.value = false;
	}
}
</script>

<template>
	<Dialog
		v-model:open="open"
		title="Ask the team for referrals"
		size="xl"
		:dismissible="!sending"
	>
		<Dialog.Description class="-mt-2 mb-3 text-p-base text-ink-gray-6">
			Share {{ context.title }} with people who might know someone
		</Dialog.Description>
		<div class="flex flex-col gap-4">
			<SettingsField
				label="Departments"
				description="Every active employee of these departments"
				group
			>
				<LinkMultiSelect
					v-model="departments"
					:doctype="LinkDocType.DEPARTMENT"
					placeholder="Add departments"
				/>
			</SettingsField>
			<SettingsField
				label="Also send to"
				description="Employees outside those departments, such as a team lead in another one. Optional."
				group
			>
				<LinkMultiSelect
					v-model="employees"
					:doctype="LinkDocType.EMPLOYEE"
					placeholder="Add employees"
				/>
			</SettingsField>
			<SettingsField label="Message" required>
				<Textarea v-model="message" :rows="5" />
			</SettingsField>
			<p class="text-p-sm text-ink-gray-6">
				Each person gets their own referral link under the message. Whoever applies through
				it is saved as their referral. Someone asked about this job in the last day is not
				emailed again.
			</p>
			<p v-if="audience.data?.no_email.length" class="text-p-sm text-ink-amber-8">
				No email address: {{ audience.data.no_email.join(", ") }}.
			</p>
		</div>

		<template #actions>
			<div class="flex flex-wrap items-center gap-2">
				<span class="flex-1" />
				<Button label="Cancel" :disabled="sending" @click="open = false" />
				<Button
					variant="solid"
					:label="count ? `Send to ${plural(count, 'person', 'people')}` : 'Send'"
					:disabled="!count || !message.trim() || audience.fetching"
					:loading="sending"
					@click="send"
				/>
			</div>
		</template>
	</Dialog>
</template>
