<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { Badge, Breadcrumbs, Button, Combobox, PageHeader } from "frappe-ui";
import DataTable, { type DataTableColumn } from "../../components/DataTable.vue";
import RefreshButton from "../../components/RefreshButton.vue";
import TableFooter from "../../components/TableFooter.vue";
import RecordDialog from "../../components/setup/RecordDialog.vue";
import FilterMenu from "../../components/FilterMenu.vue";
import DebouncedInput from "../../components/DebouncedInput.vue";
import { useQueryState } from "../../data/query";
import {
	useFilterConditions,
	useFilterMeta,
	useFilterRows,
	type FilterField,
} from "../../data/filters";
import { DocType } from "../../constants";
import { canCreate } from "../../data/boot";
import { relativeTime, shortDate } from "../../data/format";
import { useListCount, usePagedCall } from "../../data/paged";
import {
	GET_PLANS,
	GET_PLANS_COUNT,
	PLAN_STATES,
	planRoute,
	type PlanRow,
	type Plans,
	type PlanState,
} from "../../data/staffing";

const COLUMNS: DataTableColumn[] = [
	{ key: "plan", label: "Plan", width: "minmax(10rem,1.2fr)" },
	{ key: "period", label: "Period", width: "12rem" },
	{ key: "designations", label: "Designations", width: "minmax(9rem,1fr)" },
	{ key: "positions", label: "Positions", width: "5.5rem", align: "right" },
	{ key: "budget", label: "Budget", width: "8rem", align: "right" },
	{ key: "jobs", label: "Jobs", width: "4rem", align: "right" },
	{ key: "state", label: "Status", width: "6.5rem" },
	{ key: "modified", label: "Last updated", width: "7rem" },
];

const route = useRoute();
const router = useRouter();

// The quick filters (search, status menu) and the Filter menu with every Staffing
// Plan field Desk's filter offers.
type Tab = "all" | PlanState;
const tab = useQueryState<Tab>("state", "all", ["all", "draft", "submitted", "cancelled"]);
const tabs = [
	{ label: "All plans", value: "all" },
	...(Object.entries(PLAN_STATES) as [PlanState, { label: string }][]).map(([value, state]) => ({
		label: state.label,
		value,
	})),
];
const search = useQueryState("q");
const meta = useFilterMeta(DocType.STAFFING_PLAN);
const { rows: conditions, complete } = useFilterConditions();
// The search box shows as a row of the Filter menu too, so the Filter count and its
// clear button cover it, as on Jobs and Candidates.
const filterRows = useFilterRows({ q: { value: search, operator: "like" } }, conditions);
const filterFields = computed<FilterField[]>(() => [
	{
		key: "q",
		label: "Plan or department",
		control: "text",
		single: true,
		placeholder: "Type a plan or department",
		operators: [{ label: "Like", value: "like" }],
	},
	...meta.fields.value,
]);

const pageLength = ref(20);
const filters = () => ({
	state: tab.value === "all" ? undefined : tab.value,
	search: search.value || undefined,
	conditions: complete.value.length ? JSON.stringify(complete.value) : undefined,
});
const plans = usePagedCall<Plans>(GET_PLANS, filters, pageLength);
const plansCount = useListCount(GET_PLANS_COUNT, filters, () => plans.hasMore && !plans.fetching);

function refresh() {
	return Promise.all([plans.reload(), plansCount.reload()]);
}

// A row opens its plan in the dialog. `?open=<name>` opens it from a link (the Job
// page's Hiring plan tab), and leaves the URL once the dialog is open.
const canCreatePlan = canCreate(DocType.STAFFING_PLAN);
const dialogOpen = ref(false);
const openPlan = ref<string | null>(null);
function show(name: string | null) {
	openPlan.value = name;
	dialogOpen.value = true;
}
watch(
	() => route.query.open,
	(value) => {
		if (!value) return;
		show(String(value));
		const query = { ...route.query };
		delete query.open;
		router.replace({ query });
	},
	{ immediate: true }
);

// The row's link keeps the page's search, filters and sort, so opening a plan (and
// closing it) leaves the list as it was.
function rowRoute(row: PlanRow) {
	const target = planRoute(row.name);
	return { ...target, query: { ...route.query, ...target.query } };
}

function money(row: PlanRow): string {
	if (!row.budget) return "—";
	const amount = row.budget.toLocaleString(undefined, { maximumFractionDigits: 0 });
	return row.currency ? `${row.currency} ${amount}` : amount;
}

const hasFilters = computed(
	() => Boolean(search.value) || tab.value !== "all" || complete.value.length > 0
);
</script>

<template>
	<PageHeader>
		<Breadcrumbs :items="[{ label: 'Planning' }]" />
		<div class="flex items-center gap-2">
			<Button
				v-if="canCreatePlan"
				variant="solid"
				icon-left="lucide-plus"
				label="New staffing plan"
				@click="show(null)"
			/>
		</div>
	</PageHeader>

	<!-- The header names the section (Planning); the page names itself here, beside its tools. -->
	<div class="flex shrink-0 flex-wrap items-center justify-between gap-2 px-5 pb-3 pt-4">
		<h1 class="truncate text-xl font-semibold text-ink-gray-9">Staffing plans</h1>
		<div class="flex flex-wrap items-center justify-end gap-2">
			<RefreshButton :refresh="refresh" />
			<DebouncedInput
				v-model="search"
				icon
				:loading="plans.fetching && Boolean(search)"
				placeholder="Search plans"
				class="w-56"
			/>
			<Combobox
				v-model="tab"
				:options="tabs"
				trigger="button"
				hide-search
				class="w-40 shrink-0"
				aria-label="Status"
			/>
			<FilterMenu v-model="filterRows" :fields="filterFields" :busy="plans.fetching" />
		</div>
	</div>

	<div class="flex min-h-0 flex-1 flex-col px-5">
		<DataTable
			:columns="COLUMNS"
			:rows="plans.data?.rows ?? []"
			:row-route="rowRoute"
			storage-key="staffing-plans"
			min-table-width="60rem"
			:loading="plans.pending"
			:refreshing="plans.refreshing"
			:error="plans.error?.message"
			empty-title="No staffing plans"
			:empty-description="
				hasFilters
					? 'No plan matches these filters.'
					: 'Plans of the positions to fill will show here.'
			"
		>
			<template #cell="{ column, row }">
				<span v-if="column.key === 'plan'" class="flex min-w-0 flex-col gap-0.5">
					<span class="truncate font-medium text-ink-gray-9">{{ row.name }}</span>
					<span class="truncate text-xs text-ink-gray-5">
						{{ row.department || row.company }}
					</span>
				</span>
				<span v-else-if="column.key === 'period'" class="whitespace-nowrap">
					{{ shortDate(row.from_date) }} – {{ shortDate(row.to_date) }}
				</span>
				<span v-else-if="column.key === 'designations'" class="truncate">
					{{ row.designations.join(", ") || "—" }}
				</span>
				<span v-else-if="column.key === 'positions'">{{ row.positions }}</span>
				<span v-else-if="column.key === 'budget'">{{ money(row) }}</span>
				<span v-else-if="column.key === 'jobs'">{{ row.jobs ?? "—" }}</span>
				<Badge
					v-else-if="column.key === 'state'"
					:theme="PLAN_STATES[row.state as PlanState].theme"
					:label="PLAN_STATES[row.state as PlanState].label"
				/>
				<span v-else-if="column.key === 'modified'" class="whitespace-nowrap">
					{{ relativeTime(row.modified) }}
				</span>
			</template>
		</DataTable>
	</div>

	<TableFooter
		v-if="plans.data?.rows.length"
		v-model="pageLength"
		:row-count="plans.data.rows.length"
		:has-more="plans.hasMore"
		:count="plansCount.count"
		:count-more="plansCount.more"
		:count-loading="plansCount.loading"
		:loading="plans.loadingMore"
		:busy="plans.busy"
		@load-more="plans.loadMore"
		@count-all="plansCount.countAll"
	/>

	<RecordDialog
		v-model:open="dialogOpen"
		:doctype="DocType.STAFFING_PLAN"
		label="Staffing plan"
		description="The positions a company plans to fill per designation, for a period."
		:name="openPlan"
		@changed="refresh"
		@deleted="refresh"
	/>
</template>
