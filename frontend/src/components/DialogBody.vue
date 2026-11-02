<script setup lang="ts">
defineSlots<{ default: () => unknown }>();
</script>

<!-- A scroll box clips at its edges: the room inside (`py-1`, given back by `-my-1`)
     keeps the first and last control's border and focus ring visible. -->
<template>
	<div class="-mx-4 -my-1 max-h-[calc(100dvh-16rem)] overflow-y-auto px-4 py-1 sm:-mx-6 sm:px-6">
		<slot />
	</div>
</template>
