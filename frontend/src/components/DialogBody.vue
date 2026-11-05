<script setup lang="ts">
defineSlots<{ default: () => unknown }>();
</script>

<template>
	<div class="-mx-4 -my-1 max-h-[calc(100dvh-16rem)] overflow-y-auto px-4 py-1 sm:-mx-6 sm:px-6">
		<slot />
	</div>
</template>
