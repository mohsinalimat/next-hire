<script setup lang="ts">
import { computed } from "vue";
import { Breadcrumbs, Button, PageHeader, Spinner, TabButtons } from "frappe-ui";
import LinkCombobox from "../LinkCombobox.vue";
import LinkMultiSelect from "../LinkMultiSelect.vue";
import { LinkDocType } from "../../constants";
import { PERIODS, shareLink, type AnalyticsPeriod } from "../../data/analytics";

defineProps<{
	title: string;
	description: string;
	/** The page is loading new numbers. */
	loading?: boolean;
	/** Export is on when the page has a table to download. */
	canExport?: boolean;
}>();
const emit = defineEmits<{ export: [] }>();
const period = defineModel<AnalyticsPeriod>("period", { required: true });
const department = defineModel<string[]>("department", { required: true });
const hiringManager = defineModel<string>("hiringManager", { required: true });

const hiringManagerValue = computed({
	get: () => hiringManager.value || null,
	set: (value: string | null) => (hiringManager.value = value ?? ""),
});
const periodOptions = PERIODS.map((item) => ({ label: item.label, value: item.value }));
</script>

<template>
	<PageHeader>
		<Breadcrumbs :items="[{ label: 'Analytics' }, { label: title }]" />
		<span class="flex items-center gap-2">
			<Button
				icon-left="lucide-download"
				label="Export"
				:disabled="!canExport"
				@click="emit('export')"
			/>
			<Button icon-left="lucide-share-2" label="Share" @click="shareLink" />
		</span>
	</PageHeader>
	<div class="flex shrink-0 flex-wrap items-center justify-between gap-3 px-5 pb-3 pt-4">
		<div class="flex min-w-0 flex-col gap-0.5">
			<h1 class="flex items-center gap-2 truncate text-xl font-semibold text-ink-gray-9">
				{{ title }}
				<Spinner v-if="loading" class="size-4 text-ink-gray-5" aria-label="Loading" />
			</h1>
			<p class="truncate text-sm text-ink-gray-5">{{ description }}</p>
		</div>
		<div class="flex shrink-0 items-center gap-2">
			<TabButtons v-model="period" :options="periodOptions" />
			<div class="w-48">
				<LinkMultiSelect
					v-model="department"
					:doctype="LinkDocType.DEPARTMENT"
					placeholder="All departments"
				/>
			</div>
			<LinkCombobox
				:actions="false"
				v-model="hiringManagerValue"
				:doctype="LinkDocType.USER"
				placeholder="All hiring managers"
				class="w-44"
				aria-label="Hiring manager"
				hiring-first
			/>
		</div>
	</div>
</template>
