<script setup lang="ts">
import { Button, Dropdown } from "frappe-ui";
import { useRouter } from "vue-router";
import SectionCard from "../../../components/SectionCard.vue";
import DataTable, { type DataTableColumn } from "../../../components/DataTable.vue";
import { DocType, JobState } from "../../../constants";
import { canCreate } from "../../../data/boot";
import { deskUrl } from "../../../data/desk";
import { useJobFormDialog } from "../../../data/jobForm";
import { plural } from "../../../data/format";
import { jobMeta, jobRoute, useJobsCall, type JobRow, type Jobs } from "../../../data/jobs";
import { JOB_STATES } from "../../../data/status";

const ROWS = 5;
const COLUMNS: DataTableColumn[] = [
	{ key: "title", label: "Job Title", width: "minmax(0,4fr)" },
	{ key: "applied", label: "Application", width: "minmax(0,1.2fr)", align: "right" },
	{ key: "interviewed", label: "Interview", width: "minmax(0,1.2fr)", align: "right" },
	{ key: "offered", label: "Offer", width: "minmax(0,1.2fr)", align: "right" },
	{ key: "state", label: "Status", width: "minmax(0,1.6fr)" },
	{ key: "actions", label: "", width: "3rem", align: "right" },
];
const DOTS: Record<string, string> = {
	[JobState.OPEN]: "bg-surface-green-7",
	[JobState.CLOSED]: "bg-surface-gray-6",
};

const router = useRouter();
const jobs = useJobsCall<Jobs>("get_jobs", () => ({ state: "open", sort: "newest", limit: ROWS }));
const canAddJob = canCreate(DocType.JOB_OPENING);
const {
	open: jobFormOpen,
	loaded: jobFormLoaded,
	component: JobFormDialog,
	show: createJob,
} = useJobFormDialog();

function count(value: number | null): string {
	return value == null ? "—" : value ? String(value) : "-";
}

function rowRoute(job: JobRow) {
	return jobRoute(job.name);
}

function candidatesRoute(job: JobRow) {
	return { name: "Candidates", query: { job: job.name } };
}

function openCandidates(job: JobRow) {
	router.push(candidatesRoute(job));
}

function actions(job: JobRow) {
	return [
		{ label: "View candidates", icon: "lucide-users", onClick: () => openCandidates(job) },
		{
			label: "Open in Desk",
			icon: "lucide-external-link",
			onClick: () => window.open(deskUrl(DocType.JOB_OPENING, job.name), "_blank"),
		},
	];
}
</script>

<template>
	<SectionCard title="Jobs">
		<template #actions>
			<Button
				v-if="canAddJob"
				variant="ghost"
				icon-left="lucide-plus"
				label="Add new"
				@click="createJob"
			/>
		</template>
		<DataTable
			:columns="COLUMNS"
			:rows="jobs.data?.rows ?? []"
			:row-route="rowRoute"
			row-class="min-h-14"
			:skeleton-row-height="56"
			storage-key="home-jobs"
			min-table-width="47.5rem"
			:skeleton-rows="ROWS"
			:loading="jobs.pending"
			:refreshing="jobs.refreshing"
			:error="jobs.error?.message"
			empty-title="No open jobs"
			empty-description="Open jobs and their candidates will show here."
		>
			<template #cell="{ column, row: job }">
				<span v-if="column.key === 'title'" class="flex min-w-0 flex-col gap-1">
					<span class="truncate font-medium text-ink-gray-9">{{ job.title }}</span>
					<span
						v-if="jobMeta(job, job.vacancies ? plural(job.vacancies, 'opening') : '')"
						class="truncate text-xs text-ink-gray-5"
					>
						{{ jobMeta(job, job.vacancies ? plural(job.vacancies, "opening") : "") }}
					</span>
				</span>
				<span
					v-else-if="column.key === 'state'"
					class="flex items-center gap-2 text-ink-gray-8"
				>
					<span class="size-1.5 rounded-full" :class="DOTS[job.state]" />
					{{ JOB_STATES[job.state].label }}
				</span>
				<!-- The row is a link. The menu stops its click so the row does not open. -->
				<span v-else-if="column.key === 'actions'" class="relative">
					<Dropdown :options="actions(job)" align="end">
						<Button variant="ghost" :aria-label="`More actions for ${job.title}`">
							<span class="lucide-ellipsis size-4" aria-hidden="true" />
						</Button>
					</Dropdown>
				</span>
				<span v-else>
					{{ count(job[column.key as "applied" | "interviewed" | "offered"]) }}
				</span>
			</template>
		</DataTable>
	</SectionCard>

	<JobFormDialog v-if="canAddJob && jobFormLoaded" v-model:open="jobFormOpen" />
</template>
