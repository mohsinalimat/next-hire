<script setup lang="ts">
import { ref } from "vue";
import { Breadcrumbs, PageHeader, Select } from "frappe-ui";
import SectionCard from "../components/SectionCard.vue";
import DataState from "../components/state/DataState.vue";
import SkeletonBarChart from "../components/skeleton/SkeletonBarChart.vue";
import SkeletonBars from "../components/skeleton/SkeletonBars.vue";
import SkeletonDonut from "../components/skeleton/SkeletonDonut.vue";
import SkeletonLineChart from "../components/skeleton/SkeletonLineChart.vue";
import SkeletonStats from "../components/skeleton/SkeletonStats.vue";
import SkeletonTable from "../components/skeleton/SkeletonTable.vue";

// The dashboard APIs are not built yet. Until each card is wired to its API,
// it shows its empty state. Replace these with each resource's loading flag
// and row count.
const loading = false;
const empty = true;

// One date range for the whole page.
const range = ref("90");
const rangeOptions = [
	{ label: "Last 30 days", value: "30" },
	{ label: "Last 90 days", value: "90" },
	{ label: "Last 12 months", value: "365" },
];
</script>

<template>
	<PageHeader>
		<Breadcrumbs :items="[{ label: 'Dashboard', route: { name: 'Dashboard' } }]" />
		<Select v-model="range" :options="rangeOptions" class="w-40" aria-label="Date range" />
	</PageHeader>

	<div class="flex flex-col gap-4 px-5 pb-10 pt-5">
		<h1 class="text-xl font-semibold tracking-tight text-ink-gray-9">Recruitment reports</h1>

		<DataState
			:loading="loading"
			:empty="empty"
			title="No hiring numbers for this period"
			description="Open jobs, hires, applications, time to hire and offer acceptance will show here."
		>
			<template #skeleton><SkeletonStats :count="5" tiles /></template>
		</DataState>

		<div class="grid grid-cols-[repeat(auto-fit,minmax(19rem,1fr))] gap-4">
			<SectionCard title="Total application">
				<DataState
					:loading="loading"
					:empty="empty"
					title="No applications"
					description="Applications per month will show here."
				>
					<template #skeleton><SkeletonBarChart :groups="3" /></template>
				</DataState>
			</SectionCard>

			<SectionCard title="Recruitment funnel">
				<DataState
					:loading="loading"
					:empty="empty"
					title="No candidates in the funnel"
					description="How many candidates reach each stage will show here."
				>
					<template #skeleton><SkeletonBars :rows="8" shape="funnel" /></template>
				</DataState>
			</SectionCard>

			<SectionCard title="Applicants by source">
				<DataState
					:loading="loading"
					:empty="empty"
					title="No applicants"
					description="Where applicants come from will show here."
				>
					<template #skeleton><SkeletonBars :rows="6" /></template>
				</DataState>
			</SectionCard>
		</div>

		<div class="grid grid-cols-[repeat(auto-fit,minmax(19rem,1fr))] gap-4">
			<SectionCard title="Hires by department">
				<DataState
					:loading="loading"
					:empty="empty"
					title="No hires"
					description="Hires per department will show here."
				>
					<template #skeleton><SkeletonDonut /></template>
				</DataState>
			</SectionCard>

			<SectionCard title="Sources of hire">
				<DataState
					:loading="loading"
					:empty="empty"
					title="No hires"
					description="Which sources lead to hires will show here."
				>
					<template #skeleton
						><SkeletonTable :columns="[2, 1, 1, 1]" :rows="5"
					/></template>
				</DataState>
			</SectionCard>

			<SectionCard title="Hiring plan vs actual">
				<DataState
					:loading="loading"
					:empty="empty"
					title="No hiring plan"
					description="Planned and actual hires per month will show here."
				>
					<template #skeleton><SkeletonBarChart :groups="3" :series="2" /></template>
				</DataState>
			</SectionCard>
		</div>

		<SectionCard title="Average time to hire by department">
			<DataState
				:loading="loading"
				:empty="empty"
				title="No hires"
				description="Days from application to accepted offer, per department, will show here."
			>
				<template #skeleton><SkeletonBars :rows="7" /></template>
			</DataState>
		</SectionCard>

		<div class="grid grid-cols-[repeat(auto-fit,minmax(19rem,1fr))] gap-4">
			<SectionCard title="Time to fill by role type">
				<DataState
					:loading="loading"
					:empty="empty"
					title="No filled jobs"
					description="Weekly time to fill per job will show here."
				>
					<template #skeleton><SkeletonLineChart :lines="3" /></template>
				</DataState>
			</SectionCard>

			<SectionCard title="Time to fill by role type">
				<DataState
					:loading="loading"
					:empty="empty"
					title="No filled jobs"
					description="Weekly time to fill per job will show here."
				>
					<template #skeleton><SkeletonLineChart :lines="3" /></template>
				</DataState>
			</SectionCard>
		</div>

		<SectionCard title="Job pipeline">
			<DataState
				:loading="loading"
				:empty="empty"
				title="No active candidates"
				description="Candidates in each stage, per job, will show here."
			>
				<template #skeleton
					><SkeletonTable :columns="[2.2, 1, 1, 1, 1, 1, 1, 1, 1]" :rows="5"
				/></template>
			</DataState>
		</SectionCard>

		<SectionCard title="Job opening">
			<DataState
				:loading="loading"
				:empty="empty"
				title="No open jobs"
				description="Open jobs, days open and owners will show here."
			>
				<template #skeleton
					><SkeletonTable :columns="[2.2, 1.4, 0.8, 0.8, 0.9, 1.4, 1.4]" :rows="5"
				/></template>
			</DataState>
		</SectionCard>
	</div>
</template>
