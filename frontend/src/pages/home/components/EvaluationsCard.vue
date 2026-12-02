<script setup lang="ts">
import { computed, ref } from "vue";
import { Button, TabButtons } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonList from "../../../components/skeleton/SkeletonList.vue";
import EvaluationRow from "./EvaluationRow.vue";
import ViewAllDialog from "./ViewAllDialog.vue";
import { API, useHomeCall, type Evaluations } from "../utils/api";
import { useQueryState } from "../../../data/query";
import { isPhone } from "../../../data/screen";

const filter = useQueryState<"all" | "waiting" | "ready">("evaluations", "all", [
	"all",
	"waiting",
	"ready",
]);
const tabs = computed(() => [
	{ label: "All", value: "all" },
	{ label: isPhone.value ? "Waiting" : "Waiting for panel", value: "waiting" },
	{ label: isPhone.value ? "Ready" : "Ready to decide", value: "ready" },
]);

const PAGE = 5;
const evaluations = useHomeCall<Evaluations>("get_evaluations", () => ({
	tab: filter.value,
	limit: PAGE,
}));
const rows = computed(() => evaluations.data?.rows ?? []);

// View all: the dialog mounts on the first open, and its call goes out then.
const viewAll = ref(false);
const viewAllUsed = ref(false);
function openViewAll() {
	viewAllUsed.value = viewAll.value = true;
}
const tabLabel = computed(() =>
	filter.value === "all"
		? undefined
		: filter.value === "ready"
		? "Ready to decide"
		: "Waiting for panel"
);

const emptyText = computed(() =>
	filter.value === "ready"
		? {
				title: "Nothing to decide",
				description: "Interviews with all feedback in will show here.",
		  }
		: {
				title: "No evaluations",
				description:
					"Interviews of the last 30 days that wait for a decision will show here.",
		  }
);
</script>

<template>
	<SectionCard title="Evaluations" class="min-h-105">
		<template #actions>
			<TabButtons v-model="filter" :options="tabs" />
		</template>
		<DataState
			:loading="evaluations.pending"
			:refreshing="evaluations.refreshing"
			:error="evaluations.error?.message"
			:empty="!rows.length"
			:title="emptyText.title"
			:description="emptyText.description"
		>
			<template #skeleton><SkeletonList :rows="5" lead="avatar" /></template>
			<div class="flex flex-col">
				<EvaluationRow v-for="row in rows" :key="row.name" :row="row" />
				<Button
					v-if="evaluations.data?.has_more"
					variant="ghost"
					:label="
						evaluations.data.total != null
							? `View all ${evaluations.data.total}`
							: 'View all'
					"
					class="m-2 self-start"
					@click="openViewAll"
				/>
			</div>
		</DataState>
		<ViewAllDialog
			v-if="viewAllUsed"
			v-model:open="viewAll"
			title="Evaluations"
			:description="tabLabel"
			:method="API + 'get_evaluations'"
			:params="{ tab: filter }"
			:row-key="(row: Evaluations['rows'][number]) => row.name"
			:empty-title="emptyText.title"
			:empty-description="emptyText.description"
		>
			<template #row="{ row }">
				<EvaluationRow :row="row" />
			</template>
		</ViewAllDialog>
	</SectionCard>
</template>
