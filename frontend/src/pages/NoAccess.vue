<script setup lang="ts">
import { Button, Breadcrumbs, PageHeader } from "frappe-ui";
import PageMessage from "../components/PageMessage.vue";
</script>

<template>
	<PageHeader>
		<Breadcrumbs :items="[{ label: 'No access' }]" />
	</PageHeader>

	<PageMessage
		icon="lucide-lock"
		title="You do not have access to this page"
		description="Ask your HR manager for permission on the records this page shows."
	>
		<Button label="Go to Home" icon-left="lucide-house" :route="{ name: 'Home' }" />
	</PageMessage>
</template>
