<script setup lang="ts">
import { ref } from "vue";
import { Tooltip } from "frappe-ui";

/**
 * One line of text that ends in an ellipsis when it does not fit, and shows the whole
 * text in a tooltip on hover then. Text that fits gets no tooltip.
 */
defineOptions({ inheritAttrs: false });
defineProps<{ text: string }>();

const element = ref<HTMLElement | null>(null);
const cut = ref(false);
function measure() {
	cut.value = Boolean(element.value && element.value.scrollWidth > element.value.clientWidth);
}
</script>

<template>
	<!-- An empty text keeps the tooltip closed without changing the element under the pointer. -->
	<Tooltip :text="cut ? text : ''">
		<span
			ref="element"
			v-bind="$attrs"
			class="min-w-0 truncate"
			@pointerenter="measure"
			@focus="measure"
			>{{ text }}</span
		>
	</Tooltip>
</template>
