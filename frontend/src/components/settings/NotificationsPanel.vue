<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Badge, Spinner, Switch, Tooltip } from "frappe-ui";
import SettingsFooter from "./SettingsFooter.vue";
import SettingsPage from "./SettingsPage.vue";
import SettingsSection from "./SettingsSection.vue";
import { DocType } from "../../constants";
import { canRead } from "../../data/boot";
import { useCachedCall } from "../../data/call";
import { saveSetting } from "../../data/settings";
import { openSettings } from "../../data/settingsDialog";

type Choices = { enabled: number };

const choices = useCachedCall<Choices>("next_hire.api.account.get_notifications", () => ({}));
const inApp = ref(true);
watch(
	() => choices.data,
	(data) => data && (inApp.value = Boolean(data.enabled)),
	{ immediate: true }
);
const changed = computed(
	() => Boolean(choices.data) && inApp.value !== Boolean(choices.data!.enabled)
);

const canOpenReminders = canRead(DocType.NEXT_HIRE_SETTINGS);

const saving = ref(false);
async function save() {
	saving.value = true;
	try {
		const ok = await saveSetting("next_hire.api.account.save_notifications", {
			values: { enabled: inApp.value ? 1 : 0 },
		});
		if (ok) choices.reload();
	} finally {
		saving.value = false;
	}
}

const ROW = "flex items-center gap-3 px-3 py-3";

const ICON = "flex size-8 shrink-0 items-center justify-center rounded-3";
const TINTS = {
	email: "bg-surface-blue-2 text-ink-blue-7",
	inApp: "bg-surface-amber-2 text-ink-amber-7",
	slack: "bg-[#4A154B] text-white",
};
</script>

<template>
	<SettingsPage
		title="Notifications"
		description="Turn on a channel to get the same updates you already get by email."
	>
		<div v-if="choices.pending" class="flex justify-center py-16">
			<Spinner class="size-5 text-ink-gray-5" aria-label="Loading your notifications" />
		</div>
		<p v-else-if="choices.error" class="py-6 text-base text-ink-red-7">
			{{ choices.error.message }}
		</p>
		<SettingsSection v-else-if="choices.data" title="Channels">
			<ul
				class="flex flex-col divide-y divide-outline-gray-1 rounded-4 border border-outline-gray-1"
			>
				<li :class="ROW">
					<span :class="[ICON, TINTS.email]" aria-hidden="true"
						><span class="lucide-inbox size-4"
					/></span>
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="text-base text-ink-gray-9">Email</span>
						<span class="text-sm text-ink-gray-5"
							>Sent by your hiring stages and email templates</span
						>
					</span>
					<Badge label="Always on" />
				</li>
				<li :class="ROW">
					<span :class="[ICON, TINTS.inApp]" aria-hidden="true"
						><span class="lucide-bell size-4"
					/></span>
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="text-base text-ink-gray-9">In-app notifications</span>
						<span class="text-sm text-ink-gray-5"
							>Show the same updates in the bell menu in Next Hire</span
						>
					</span>
					<Switch v-model="inApp" aria-label="In-app notifications" />
				</li>
				<li :class="ROW">
					<span :class="[ICON, TINTS.slack]" aria-hidden="true"
						><span class="lucide-hash size-4"
					/></span>
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="text-base text-ink-gray-9">Slack notifications</span>
						<span class="text-sm text-ink-gray-5"
							>Send the same updates as Slack messages, using the workspace connected
							in Integrations</span
						>
					</span>
					<Tooltip text="Coming soon: Slack is not connected to Next Hire yet">
						<span>
							<Switch
								:model-value="false"
								disabled
								aria-label="Slack notifications"
							/>
						</span>
					</Tooltip>
				</li>
			</ul>
			<p
				class="flex items-start gap-2 rounded-4 bg-surface-gray-1 px-3 py-2.5 text-p-sm text-ink-gray-6"
			>
				<span
					class="lucide-sparkles mt-0.5 size-4 shrink-0 text-ink-gray-5"
					aria-hidden="true"
				/>
				<span>
					Candidate and team emails go out when a candidate reaches a stage with an email
					template set, so there is nothing to turn on here. Feedback reminders are set
					for everyone by your HR manager in
					<button
						v-if="canOpenReminders"
						type="button"
						class="text-ink-gray-8 underline underline-offset-2"
						@click="openSettings('interviews')"
					>
						Interviews</button
					><template v-else>Interviews</template>.
				</span>
			</p>
		</SettingsSection>
	</SettingsPage>
	<SettingsFooter
		editable
		note="Only affects you"
		:changed="changed"
		:saving="saving"
		@cancel="choices.data && (inApp = Boolean(choices.data.enabled))"
		@save="save"
	/>
</template>
