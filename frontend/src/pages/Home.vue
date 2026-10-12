<script setup lang="ts">
import { ref } from "vue";
import { Breadcrumbs, Button, PageHeader, TabButtons } from "frappe-ui";
import SectionCard from "../components/SectionCard.vue";
import DataState from "../components/state/DataState.vue";
import SkeletonCalendar from "../components/skeleton/SkeletonCalendar.vue";
import SkeletonList from "../components/skeleton/SkeletonList.vue";
import SkeletonStats from "../components/skeleton/SkeletonStats.vue";
import SkeletonTable from "../components/skeleton/SkeletonTable.vue";
import { DocType } from "../constants";
import { boot, canCreate, canRead } from "../data/boot";

// The home APIs are not built yet. Until each section is wired to its API,
// it shows its empty state. Replace these with each resource's loading flag
// and row count.
const loading = false;
const empty = true;

// Each card renders only when the user can read the doctype it shows. A card
// that is not rendered never calls its API.
const show = {
	stats: canRead(DocType.JOB_APPLICANT),
	interviews: canRead(DocType.INTERVIEW),
	jobs: canRead(DocType.JOB_OPENING),
	applicants: canRead(DocType.JOB_APPLICANT),
	tasks: canRead(DocType.TODO),
	offers: canRead(DocType.JOB_OFFER),
	evaluations: canRead(DocType.INTERVIEW_FEEDBACK),
	leave: canRead(DocType.LEAVE_APPLICATION),
};
const canAddJob = canCreate(DocType.JOB_OPENING);

const interviewRange = ref("today");
const interviewTabs = [
	{ label: "Today", value: "today" },
	{ label: "This week", value: "week" },
	{ label: "Past events", value: "past" },
];

const evaluationFilter = ref("all");
const evaluationTabs = [
	{ label: "All", value: "all" },
	{ label: "Waiting for panel", value: "waiting" },
	{ label: "Ready to decide", value: "ready" },
];
</script>

<template>
	<PageHeader>
		<Breadcrumbs :items="[{ label: 'Home', route: { name: 'Home' } }]" />
	</PageHeader>

	<div class="flex flex-col gap-4 px-5 pb-10 pt-5">
		<h1 class="text-xl font-semibold tracking-tight text-ink-gray-9">
			Hey {{ boot.fullName }}
		</h1>

		<DataState
			v-if="show.stats"
			:loading="loading"
			:empty="empty"
			title="No hiring numbers yet"
			description="Open roles, new applicants, interviews, offers and hires will show here."
		>
			<template #skeleton><SkeletonStats :count="5" tiles /></template>
		</DataState>

		<div v-if="show.interviews" class="grid gap-4 lg:grid-cols-[minmax(0,1fr)_20rem]">
			<SectionCard title="Interviews">
				<template #actions>
					<TabButtons v-model="interviewRange" :options="interviewTabs" />
				</template>
				<DataState
					:loading="loading"
					:empty="empty"
					title="No interviews"
					description="Interviews you are on the panel for will show here."
				>
					<template #skeleton><SkeletonList :rows="4" lead="icon" /></template>
				</DataState>
			</SectionCard>

			<SectionCard title="Calendar">
				<DataState
					:loading="loading"
					:empty="empty"
					title="Nothing scheduled"
					description="Interview days will be marked here."
				>
					<template #skeleton><SkeletonCalendar /></template>
				</DataState>
			</SectionCard>
		</div>

		<SectionCard v-if="show.jobs" title="Jobs">
			<template v-if="canAddJob" #actions>
				<Button label="Add new" icon-left="lucide-plus" href="/app/job-opening/new" />
			</template>
			<DataState
				:loading="loading"
				:empty="empty"
				title="No jobs yet"
				description="Jobs you recruit for will show here."
			>
				<template #skeleton>
					<SkeletonTable :columns="[4, 1.2, 1.2, 1.2, 1.6]" :rows="4" />
				</template>
			</DataState>
		</SectionCard>

		<div class="grid grid-cols-[repeat(auto-fit,minmax(20rem,1fr))] gap-4">
			<SectionCard v-if="show.applicants" title="Applicants to review">
				<DataState
					:loading="loading"
					:empty="empty"
					title="No new applicants"
					description="New applications will show here for you to shortlist."
				>
					<template #skeleton><SkeletonList :rows="4" lead="avatar" /></template>
				</DataState>
			</SectionCard>

			<SectionCard v-if="show.tasks" title="My tasks">
				<DataState
					:loading="loading"
					:empty="empty"
					title="No tasks"
					description="Tasks assigned to you will show here."
				>
					<template #skeleton><SkeletonList :rows="4" lead="icon" /></template>
				</DataState>
			</SectionCard>

			<SectionCard v-if="show.offers" title="Offers awaiting reply">
				<DataState
					:loading="loading"
					:empty="empty"
					title="No offers waiting"
					description="Offers sent to candidates will show here until they reply."
				>
					<template #skeleton><SkeletonList :rows="3" lead="avatar" /></template>
				</DataState>
			</SectionCard>
		</div>

		<div class="grid grid-cols-[repeat(auto-fit,minmax(20rem,1fr))] gap-4">
			<SectionCard v-if="show.evaluations" title="Evaluations">
				<template #actions>
					<TabButtons v-model="evaluationFilter" :options="evaluationTabs" />
				</template>
				<DataState
					:loading="loading"
					:empty="empty"
					title="No evaluations"
					description="Interviews waiting for panel feedback will show here."
				>
					<template #skeleton><SkeletonList :rows="4" lead="avatar" /></template>
				</DataState>
			</SectionCard>

			<SectionCard v-if="show.leave" title="Your time-off balances">
				<DataState
					:loading="loading"
					:empty="empty"
					title="No leave balances"
					description="Your leave balances will show here when HR allocates leave."
				>
					<template #skeleton><SkeletonStats :count="4" /></template>
				</DataState>
			</SectionCard>
		</div>
	</div>
</template>
