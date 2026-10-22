<script setup lang="ts">
import { computed } from "vue";
import SectionCard from "../../../components/SectionCard.vue";
import { DocType, JobState } from "../../../constants";
import { canRead } from "../../../data/boot";
import { planRoute } from "../../../data/staffing";
import { plural, shortDate } from "../../../data/format";
import { salaryRange, type Job } from "../utils/api";

const props = defineProps<{ job: Job }>();

/** A row with `route` links its value to that app page. */
type Row = { label: string; value: string | null; route?: object };

const openings = computed<Row[]>(() => {
	const job = props.job;
	return [
		{ label: "Openings", value: job.vacancies ? String(job.vacancies) : null },
		{
			label: "Staffing plan",
			value: job.staffing_plan
				? `${job.staffing_plan} · ${plural(job.planned_vacancies ?? 0, "planned opening")}`
				: null,
			route:
				job.staffing_plan && canRead(DocType.STAFFING_PLAN)
					? planRoute(job.staffing_plan)
					: undefined,
		},
		{ label: "Posted", value: shortDate(job.posted_on) },
		{ label: "Closes", value: job.closes_on ? shortDate(job.closes_on) : null },
		job.state === JobState.CLOSED
			? { label: "Closed", value: shortDate(job.closed_on) }
			: { label: "Days open", value: String(job.days_open) },
	];
});

const role = computed<Row[]>(() => [
	{ label: "Designation", value: props.job.designation },
	{ label: "Department", value: props.job.department },
	{ label: "Employment type", value: props.job.employment_type },
	{ label: "Job type", value: props.job.job_type },
	{ label: "Location", value: props.job.location },
	{ label: "Work mode", value: props.job.work_mode },
	{ label: "Company", value: props.job.company },
]);

const budget = computed<Row[]>(() => [{ label: "Salary range", value: salaryRange(props.job) }]);

const cards = computed(() => [
	{ title: "Openings and dates", rows: openings.value },
	{ title: "Role", rows: role.value },
	{ title: "Budget", rows: budget.value },
]);
</script>

<template>
	<div class="grid grid-cols-[repeat(auto-fit,minmax(min(100%,23.75rem),1fr))] gap-4 p-5">
		<SectionCard v-for="card in cards" :key="card.title" :title="card.title">
			<dl class="grid grid-cols-[9.375rem_minmax(0,1fr)]">
				<template v-for="row in card.rows" :key="row.label">
					<dt class="border-t border-outline-gray-1 py-2 text-ink-gray-5">
						{{ row.label }}
					</dt>
					<dd
						class="min-w-0 break-words border-t border-outline-gray-1 py-2"
						:class="row.value ? 'text-ink-gray-8' : 'text-ink-gray-4'"
					>
						<RouterLink
							v-if="row.route && row.value"
							:to="row.route"
							class="underline decoration-outline-gray-3 underline-offset-2 hover:decoration-ink-gray-5"
						>
							{{ row.value }}
						</RouterLink>
						<template v-else>{{ row.value || "Not set" }}</template>
					</dd>
				</template>
			</dl>
		</SectionCard>
	</div>
</template>
