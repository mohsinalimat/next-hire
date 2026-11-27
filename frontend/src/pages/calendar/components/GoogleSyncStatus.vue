<script setup lang="ts">
import { computed, ref } from "vue";
import { Button, toast } from "frappe-ui";
import { relativeTime } from "../../../data/format";
import { syncGoogleCalendar, useGoogle } from "../../../data/integrations";
import { showError } from "../../../data/notify";

/**
 * The board's "Google Calendar synced 2 min ago" in the Calendar header, for a user
 * with a connected Google Calendar. A click syncs now.
 */
defineProps<{ /** Only the icon, for a phone's header. */ compact?: boolean }>();
const emit = defineEmits<{ synced: [] }>();

const google = useGoogle();
const syncing = ref(false);
const calendar = computed(() => google.data?.calendar);

const label = computed(() => {
	if (syncing.value) return "Syncing Google Calendar";
	return calendar.value?.synced_at
		? `Google Calendar synced ${relativeTime(calendar.value.synced_at)}`
		: "Sync Google Calendar";
});

async function sync() {
	syncing.value = true;
	try {
		await syncGoogleCalendar();
		toast.success("Google Calendar synced");
		await google.reload();
		emit("synced");
	} catch (error) {
		showError(error, "Could not sync Google Calendar");
	} finally {
		syncing.value = false;
	}
}
</script>

<template>
	<Button
		v-if="calendar?.connected && compact"
		variant="ghost"
		:aria-label="label"
		:title="calendar.pull ? label : 'Turn on Bring Google events in to sync'"
		:disabled="!calendar.pull || syncing"
		@click="sync"
	>
		<template #icon>
			<span
				class="lucide-refresh-cw size-4 text-ink-gray-5"
				:class="{ 'animate-spin': syncing }"
				aria-hidden="true"
			/>
		</template>
	</Button>
	<Button
		v-else-if="calendar?.connected"
		variant="ghost"
		:title="calendar.pull ? 'Sync now' : 'Turn on Bring Google events in to sync'"
		:disabled="!calendar.pull || syncing"
		@click="sync"
	>
		<template #prefix>
			<span
				class="lucide-refresh-cw size-3.5 text-ink-gray-5"
				:class="{ 'animate-spin': syncing }"
				aria-hidden="true"
			/>
		</template>
		<span class="text-sm text-ink-gray-5">{{ label }}</span>
	</Button>
</template>
