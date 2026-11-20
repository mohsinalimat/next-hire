<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from "vue";
import { Button, Tooltip } from "frappe-ui";
import { copyText } from "../data/clipboard";

/**
 * Copies `text` to the clipboard and says so on the button itself, as frappe-ui's own
 * code block does: the icon turns to a tick and the tooltip to "Copied" for a moment
 * (a cross and "Could not copy" when the browser refuses). No toast, so it works inside
 * dialogs, where closing a toast would close the dialog.
 */
const props = withDefaults(
	defineProps<{
		text: string;
		/** Shown next to the icon; empty makes an icon button. */
		label?: string;
		/** Names the button when it has no label. */
		ariaLabel?: string;
		variant?: "solid" | "subtle" | "outline" | "ghost";
		disabled?: boolean;
	}>(),
	{ label: "", ariaLabel: "Copy", variant: "ghost", disabled: false }
);

const SHOW_MS = 2000;
const state = ref<"idle" | "copied" | "failed">("idle");
let timer: ReturnType<typeof setTimeout> | undefined;

async function copy() {
	clearTimeout(timer);
	state.value = (await copyText(props.text)) ? "copied" : "failed";
	timer = setTimeout(() => (state.value = "idle"), SHOW_MS);
}
onBeforeUnmount(() => clearTimeout(timer));

const icon = computed(() =>
	state.value === "copied"
		? "lucide-check"
		: state.value === "failed"
		? "lucide-x"
		: "lucide-copy"
);
const text = computed(() =>
	state.value === "copied" ? "Copied" : state.value === "failed" ? "Could not copy" : props.label
);
const name = computed(() =>
	state.value === "idle"
		? props.ariaLabel
		: state.value === "copied"
		? "Copied"
		: "Could not copy"
);
</script>

<template>
	<Button
		v-if="label"
		:variant="variant"
		:label="text"
		:disabled="disabled || !props.text"
		@click="copy"
	>
		<template #prefix>
			<Transition
				mode="out-in"
				enter-active-class="transition duration-150 ease-out"
				enter-from-class="scale-50 opacity-0"
				leave-active-class="transition duration-100 ease-in"
				leave-to-class="scale-50 opacity-0"
			>
				<span :key="icon" class="size-4" :class="icon" aria-hidden="true" />
			</Transition>
		</template>
	</Button>
	<Tooltip v-else :text="name" :hover-delay="300">
		<Button
			:variant="variant"
			:aria-label="name"
			:disabled="disabled || !props.text"
			@click="copy"
		>
			<template #icon>
				<Transition
					mode="out-in"
					enter-active-class="transition duration-150 ease-out"
					enter-from-class="scale-50 opacity-0"
					leave-active-class="transition duration-100 ease-in"
					leave-to-class="scale-50 opacity-0"
				>
					<span :key="icon" class="size-4" :class="icon" aria-hidden="true" />
				</Transition>
				<span class="sr-only" aria-live="polite">{{ state === "idle" ? "" : name }}</span>
			</template>
		</Button>
	</Tooltip>
</template>
