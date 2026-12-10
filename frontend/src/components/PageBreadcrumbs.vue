<script setup lang="ts">
import { computed } from "vue";
import { Breadcrumbs } from "frappe-ui";
import type { RouteLocationRaw } from "vue-router";
import { isPhone } from "../data/screen";

type Crumb = { label: string; route: RouteLocationRaw };

const props = defineProps<{ items: Crumb[] }>();

const parent = computed(() => props.items.at(-2));
const current = computed(() => props.items.at(-1));
</script>

<template>
	<nav
		v-if="isPhone && parent && current"
		aria-label="Breadcrumb"
		class="flex min-w-0 items-center whitespace-nowrap"
	>
		<RouterLink
			:to="parent.route"
			:title="parent.label"
			class="max-w-28 shrink-0 truncate rounded-4 px-0.5 py-1 text-lg-medium text-ink-gray-5 hover:text-ink-gray-7"
		>
			{{ parent.label }}
		</RouterLink>
		<span class="mx-0.5 text-base text-ink-gray-4" aria-hidden="true">/</span>
		<RouterLink
			:to="current.route"
			:title="current.label"
			aria-current="page"
			class="min-w-0 truncate rounded-4 px-0.5 py-1 text-lg-medium text-ink-gray-9"
		>
			{{ current.label }}
		</RouterLink>
	</nav>
	<Breadcrumbs v-else :items="items" />
</template>
