<script setup lang="ts">
import { ref } from "vue";
import { Button, Dialog } from "frappe-ui";

/**
 * Asks before an action emails someone (Nudge, Remind), so a click by mistake sends
 * nothing. `send` returns whether it sent: the dialog closes then, and stays open on
 * an error (the caller shows it).
 */
const props = defineProps<{
	title: string;
	message: string;
	confirmLabel?: string;
	send: () => Promise<boolean>;
}>();
const open = defineModel<boolean>("open", { default: false });

const sending = ref(false);
async function confirm() {
	sending.value = true;
	try {
		if (await props.send()) open.value = false;
	} finally {
		sending.value = false;
	}
}
</script>

<template>
	<Dialog v-model:open="open" :title="title" :dismissible="!sending">
		<Dialog.Description class="-mt-2 text-p-base text-ink-gray-6">
			{{ message }}
		</Dialog.Description>

		<template #actions>
			<div class="flex justify-end gap-2">
				<Button label="Cancel" :disabled="sending" @click="open = false" />
				<Button
					variant="solid"
					:label="confirmLabel ?? 'Send reminder'"
					:loading="sending"
					@click="confirm"
				/>
			</div>
		</template>
	</Dialog>
</template>
