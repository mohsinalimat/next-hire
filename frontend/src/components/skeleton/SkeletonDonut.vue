<script setup lang="ts">
withDefaults(defineProps<{ legendRows?: number }>(), { legendRows: 6 });
</script>

<template>
	<div class="flex flex-wrap items-center gap-6">
		<div class="relative size-36 shrink-0 rounded-full border-[18px] border-outline-gray-2">
			<div class="absolute inset-0 m-auto h-4 w-10 rounded-1 bg-surface-gray-2" />
		</div>
		<div class="flex min-w-40 flex-1 flex-col gap-2.5">
			<div v-for="i in legendRows" :key="i" class="flex items-center gap-2">
				<div class="size-2.5 shrink-0 rounded-full bg-surface-gray-2" />
				<div class="h-3 flex-1 rounded-1 bg-surface-gray-2" />
				<div class="h-3 w-12 rounded-1 bg-surface-gray-2" />
			</div>
		</div>
	</div>
</template>
