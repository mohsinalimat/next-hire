<script setup lang="ts">
import { Button, toast } from "frappe-ui";
import { CAREERS_ROUTE } from "../constants";

async function copyLink() {
	const url = `${window.location.origin}${CAREERS_ROUTE}`;
	try {
		await window.navigator.clipboard.writeText(url);
		toast.success("Careers page link copied");
	} catch {
		toast.error(`Could not copy. The link is ${url}`);
	}
}
</script>

<template>
	<Button icon-left="lucide-link" label="Share careers page" @click="copyLink" />
</template>
