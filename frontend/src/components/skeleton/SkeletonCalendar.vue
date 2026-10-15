<template>
	<!-- Month grid: weekday row, then five weeks of day cells. -->
	<div class="flex flex-col gap-3">
		<div class="h-3.5 w-24 rounded-1 bg-surface-gray-2" />
		<div class="grid grid-cols-7 justify-items-center gap-y-3">
			<div v-for="i in 7" :key="`w${i}`" class="h-2.5 w-4 rounded-1 bg-surface-gray-2" />
			<div v-for="i in 35" :key="i" class="size-6 rounded-3 bg-surface-gray-2" />
		</div>
	</div>
</template>
