<script setup lang="ts">
import { computed } from "vue";
import { Button } from "frappe-ui";
import { useGoogle } from "../../../data/integrations";
import { openSettings } from "../../../data/settingsDialog";

/**
 * For a user who cannot send Google invites: either no calendar is connected, or it is
 * connected with "Send interviews to Google" (push) off. Says which, and opens Integrations.
 */
const google = useGoogle();
const pushOff = computed(() => Boolean(google.data?.calendar?.connected));
</script>

<template>
	<span class="flex items-center justify-between gap-2 text-xs text-ink-gray-5">
		{{
			pushOff
				? "Calendar invites need Send interviews to Google turned on."
				: "Connect your Google Calendar to send calendar invites."
		}}
		<Button
			size="sm"
			:label="pushOff ? 'Open settings' : 'Connect'"
			class="shrink-0"
			@click="openSettings('integrations')"
		/>
	</span>
</template>
