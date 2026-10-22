<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Button, Dialog, TextInput, toast } from "frappe-ui";
import LinkCombobox from "../../../components/LinkCombobox.vue";
import SettingsField from "../../../components/settings/SettingsField.vue";
import { LinkDocType } from "../../../constants";
import { boot } from "../../../data/boot";
import { useCachedCall } from "../../../data/call";
import type { JobCareers } from "../utils/api";

/**
 * A referral link to the job's post on the careers site: the post's address with the
 * referral parameter of Next Hire Settings set to the referrer's Employee ID. The
 * careers site keeps it and saves the applicant as an Employee Referral of that
 * employee. "Referred by" starts on the current user.
 */
const props = defineProps<{ job: string; careers: JobCareers; title: string }>();
const open = defineModel<boolean>("open", { default: false });

const user = ref<string | null>(boot.user ?? null);
watch(open, (isOpen) => isOpen && (user.value = boot.user ?? null));

// The current user's Employee comes with the job; anyone else's is looked up.
const isMe = computed(() => user.value === boot.user);
const lookup = useCachedCall<{ employee: string | null }>(
	"next_hire.api.jobs.get_referrer",
	() => ({ name: props.job, user: user.value }),
	() => open.value && Boolean(user.value) && !isMe.value
);
// While a lookup runs, the cached call still holds the last user's answer, and after
// a failed one it may too. Show no employee then, so the link never credits someone else.
const looking = computed(() => !isMe.value && Boolean(user.value) && lookup.fetching);
const failed = computed(() => !isMe.value && Boolean(user.value) && Boolean(lookup.error));
const employee = computed(() => {
	if (isMe.value) return props.careers.employee;
	if (looking.value || failed.value) return null;
	return lookup.data?.employee ?? null;
});

const link = computed(() => {
	if (!employee.value || !props.careers.referral_parameter) return "";
	const url = new URL(props.careers.url);
	url.searchParams.set(props.careers.referral_parameter, employee.value);
	return url.toString();
});

async function copy() {
	try {
		await window.navigator.clipboard.writeText(link.value);
		toast.success("Referral link copied");
	} catch {
		toast.error(`Could not copy. The link is ${link.value}`);
	}
}
</script>

<template>
	<Dialog v-model:open="open" title="Referral link" size="lg">
		<Dialog.Description class="-mt-2 mb-4 text-p-base text-ink-gray-6">
			Share it to refer someone to {{ title }}. Who applies through it is saved as a referral
			of the person below.
		</Dialog.Description>
		<div class="flex flex-col gap-4">
			<SettingsField
				label="Referred by"
				required
				:description="
					user && !looking && !failed && !employee
						? 'This user has no active Employee record, so the careers site cannot credit the referral. Pick someone who has one.'
						: undefined
				"
			>
				<LinkCombobox
					v-model="user"
					:doctype="LinkDocType.USER"
					required
					placeholder="Pick who refers"
					:value-label="isMe ? boot.fullName : null"
				/>
			</SettingsField>
			<SettingsField label="Link">
				<TextInput
					:model-value="link"
					readonly
					:placeholder="
						looking
							? 'Finding their employee record…'
							: failed
							? 'Could not find their employee record'
							: 'No link yet'
					"
					aria-label="Referral link"
					@focus="(event: FocusEvent) => (event.target as HTMLInputElement).select()"
				/>
			</SettingsField>
		</div>
		<template #actions>
			<div class="flex justify-end gap-2">
				<Button label="Close" @click="open = false" />
				<Button
					variant="solid"
					icon-left="lucide-copy"
					label="Copy link"
					:disabled="!link"
					:loading="looking"
					@click="copy"
				/>
			</div>
		</template>
	</Dialog>
</template>
