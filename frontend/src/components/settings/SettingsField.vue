<script setup lang="ts">
import { useId } from "vue";

/**
 * A field with its label above and an optional description below. It is a `<label>`,
 * so a click on the caption focuses the input. Pass `group` when the control holds
 * several buttons (a rich text editor and its toolbar, tab buttons): a browser sends
 * every click inside a `<label>` to its first button, which would toggle the editor's
 * first toolbar button or pick the first tab. A group is a `div` named by its caption.
 */
const props = defineProps<{
	label: string;
	description?: string;
	required?: boolean;
	group?: boolean;
}>();
const captionId = useId();
</script>

<template>
	<component
		:is="props.group ? 'div' : 'label'"
		class="flex min-w-0 flex-col gap-1.5"
		:role="props.group ? 'group' : undefined"
		:aria-labelledby="props.group ? captionId : undefined"
	>
		<span :id="captionId" class="text-sm text-ink-gray-7">
			{{ label }}
			<template v-if="required">
				<span class="select-none text-ink-red-5" aria-hidden="true">*</span>
				<span class="sr-only">(required)</span>
			</template>
		</span>
		<slot />
		<span v-if="description" class="text-p-sm text-ink-gray-5">{{ description }}</span>
	</component>
</template>
