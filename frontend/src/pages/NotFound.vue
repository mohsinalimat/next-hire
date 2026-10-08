<script setup lang="ts">
import { useRouter } from "vue-router";
import { Button, Icon } from "frappe-ui";

const router = useRouter();
</script>

<template>
	<div class="flex items-center min-h-screen px-4 py-12 sm:px-6 md:px-8 lg:px-12 xl:px-16">
		<div class="w-full space-y-6 text-center">
			<div class="space-y-3">
				<h1 class="text-6xl sm:font-bold font-bold tracking-tighter sm:text-10xl">404</h1>
				<p class="text-ink-gray-5 text-base">
					Sorry, we couldn't find the page you're looking for.
				</p>
			</div>
			<Button @click="router.push('/')">
				<template #prefix>
					<Icon icon="lucide-arrow-left" class="size-4" />
				</template>
				Return to Home
			</Button>
		</div>
	</div>
</template>
