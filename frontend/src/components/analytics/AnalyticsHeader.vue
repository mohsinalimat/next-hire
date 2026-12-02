<script setup lang="ts">
import { computed } from "vue";
import { Breadcrumbs, Button, Dropdown, PageHeader, Spinner, TabButtons } from "frappe-ui";
import LinkCombobox from "../LinkCombobox.vue";
import LinkMultiSelect from "../LinkMultiSelect.vue";
import PhoneToolbar from "../PhoneToolbar.vue";
import { LinkDocType } from "../../constants";
import { PERIODS, shareLink, type AnalyticsPeriod } from "../../data/analytics";
import { isPhone } from "../../data/screen";

const props = defineProps<{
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

const phoneActions = computed(() => [
	{
		label: "Export",
		icon: "lucide-download",
		disabled: !props.canExport,
		onClick: () => emit("export"),
	},
	{ label: "Share", icon: "lucide-share-2", onClick: shareLink },
]);
</script>

<template>
	<PageHeader>
		<Breadcrumbs :items="[{ label: 'Analytics' }, { label: title }]" />
		<Dropdown v-if="isPhone" :options="phoneActions" align="end">
			<Button icon="lucide-ellipsis" aria-label="More actions" class="shrink-0" />
		</Dropdown>
		<span v-else class="flex shrink-0 items-center gap-2">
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
		<div class="flex max-w-full shrink-0 flex-wrap items-center gap-2">
			<PhoneToolbar :active="Boolean(department.length || hiringManagerValue)">
				<TabButtons v-model="period" :options="periodOptions" />
				<template #more>
					<div class="w-48">
						<LinkMultiSelect
							v-model="department"
							:doctype="LinkDocType.DEPARTMENT"
							placeholder="All departments"
						/>
					</div>
					<div class="w-44">
						<LinkCombobox
							:actions="false"
							v-model="hiringManagerValue"
							:doctype="LinkDocType.USER"
							placeholder="All hiring managers"
							aria-label="Hiring manager"
							hiring-first
						/>
					</div>
				</template>
			</PhoneToolbar>
		</div>
	</div>
</template>
