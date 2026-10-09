<script setup lang="ts">
import { Breadcrumbs, PageHeader } from "frappe-ui";
import { useRoute } from "vue-router";
import PageMessage from "../components/PageMessage.vue";

const route = useRoute();
</script>

<template>
	<PageHeader>
		<Breadcrumbs :items="[{ label: route.meta.title ?? '', route: route.path }]" />
	</PageHeader>

	<PageMessage
		icon="lucide-construction"
		:title="`${route.meta.title} is coming soon`"
		description="This page is not built yet. Check back after the next release."
	/>
</template>
