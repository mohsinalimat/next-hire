<script setup lang="ts">
import { ref, watch } from "vue";
import {
	Button,
	SettingsContent,
	SettingsDialog,
	SettingsNavGroup,
	SettingsNavItem,
	SettingsPanel,
	SettingsSidebar,
	Spinner,
} from "frappe-ui";
import PageMessage from "../PageMessage.vue";
import GeneralPanel from "./GeneralPanel.vue";
import StagesPanel from "./StagesPanel.vue";
import FunnelPanel from "./FunnelPanel.vue";
import { useSettings } from "../../data/settings";

const open = defineModel<boolean>("open", { required: true });

const tab = ref("general");

const settings = useSettings();
watch(open, (isOpen, wasOpen) => isOpen && wasOpen === false && settings.reload());
</script>

<template>
	<SettingsDialog v-model:open="open" v-model:tab="tab" :unmount-on-hide="false">
		<SettingsSidebar>
			<span class="block px-2 pb-1 pt-1 text-lg-medium text-ink-gray-9" aria-hidden="true">
				Settings
			</span>
			<SettingsNavGroup label="Workspace">
				<SettingsNavItem value="general">
					<template #prefix>
						<span
							class="lucide-settings-2 size-4 text-ink-gray-6"
							aria-hidden="true"
						/>
					</template>
					General
				</SettingsNavItem>
				<SettingsNavItem v-if="settings.data?.stages" value="stages">
					<template #prefix>
						<span class="lucide-list size-4 text-ink-gray-6" aria-hidden="true" />
					</template>
					Hiring stages
					<template #suffix>
						<span class="text-xs tabular-nums text-ink-gray-5">{{
							settings.data.stages.total
						}}</span>
					</template>
				</SettingsNavItem>
				<SettingsNavItem v-if="settings.data?.funnel" value="funnel">
					<template #prefix>
						<span class="lucide-filter size-4 text-ink-gray-6" aria-hidden="true" />
					</template>
					Recruitment funnel
				</SettingsNavItem>
			</SettingsNavGroup>
		</SettingsSidebar>

		<SettingsContent>
			<div v-if="settings.pending" class="flex flex-1 items-center justify-center">
				<Spinner class="size-5 text-ink-gray-5" aria-label="Loading the settings" />
			</div>
			<PageMessage
				v-else-if="!settings.data"
				icon="lucide-settings"
				title="Could not load the settings"
				:description="settings.error?.message ?? 'Try again.'"
			>
				<Button label="Try again" @click="settings.reload()" />
			</PageMessage>
			<template v-else>
				<SettingsPanel value="general">
					<GeneralPanel :settings="settings.data" @saved="settings.reload()" />
				</SettingsPanel>
				<SettingsPanel v-if="settings.data.stages" value="stages">
					<StagesPanel :stages="settings.data.stages" @changed="settings.reload()" />
				</SettingsPanel>
				<SettingsPanel v-if="settings.data.funnel" value="funnel">
					<FunnelPanel :funnel="settings.data.funnel" @changed="settings.reload()" />
				</SettingsPanel>
			</template>
		</SettingsContent>
	</SettingsDialog>
</template>
