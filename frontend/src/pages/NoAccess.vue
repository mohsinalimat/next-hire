<script setup lang="ts">
import { Button, Breadcrumbs, PageHeader } from "frappe-ui";
import PageMessage from "../components/PageMessage.vue";
import { DESK_ROUTE } from "../constants";

defineProps<{
	/** The page the user opened, for the breadcrumb. */
	page?: string;
	/** The user cannot use Next Hire at all, so there is no Home to go back to. */
	app?: boolean;
}>();
</script>

<template>
	<PageHeader>
		<Breadcrumbs :items="[{ label: page || (app ? 'Next Hire' : 'No access') }]" />
	</PageHeader>

	<PageMessage
		v-if="app"
		icon="lucide-lock"
		title="You do not have enough access"
		description="Next Hire needs read access to candidates or interviews. Contact your HR manager to request it."
	>
		<Button label="Open Desk" icon-left="lucide-external-link" :href="DESK_ROUTE" />
	</PageMessage>
	<PageMessage
		v-else
		icon="lucide-lock"
		title="You do not have access to this page"
		description="Contact your HR manager to request access to these records."
	>
		<Button label="Go to Home" icon-left="lucide-house" :route="{ name: 'Home' }" />
	</PageMessage>
</template>
