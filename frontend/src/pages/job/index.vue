<script setup lang="ts">
import { placeLabel } from "../../data/jobs";
import { computed, onBeforeUnmount, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import {
	Badge,
	Breadcrumbs,
	Button,
	Dropdown,
	PageHeader,
	Spinner,
	TabList,
	TabPanel,
	Tabs,
	TabTrigger,
	toast,
} from "frappe-ui";
import PageMessage from "../../components/PageMessage.vue";
import JobSummary from "./components/JobSummary.vue";
import CandidatesTab from "./components/CandidatesTab.vue";
import PlanTab from "./components/PlanTab.vue";
import PostingTab from "./components/PostingTab.vue";
import AddCandidateMenu from "../../components/candidates/add/AddCandidateMenu.vue";
import JobTypeBadge from "../../components/jobs/JobTypeBadge.vue";
import { DocType, JobState } from "../../constants";
import { canCreate, canWrite } from "../../data/boot";
import { copyText } from "../../data/clipboard";
import { showError } from "../../data/notify";
import { refreshAll, useCachedCall } from "../../data/call";
import { deskUrl } from "../../data/desk";
import { useJobFormDialog, type JobFormTab } from "../../data/jobForm";
import { shortDate } from "../../data/format";
import { useQueryState } from "../../data/query";
import { JOB_PRIORITIES, JOB_STATES } from "../../data/status";
import { JOB_TABS, type Job, type JobTab } from "./utils/api";

// A panel fills the space under the tabs only while it is open. A plain `flex`
// would override the `hidden` attribute of the closed panels.
const PANEL = "hidden min-h-0 flex-1 flex-col data-[state=active]:flex";

const route = useRoute();
const router = useRouter();
const name = computed(() => String(route.params.name));

const job = useCachedCall<Job>("next_hire.api.jobs.get_job", () => ({ name: name.value }));
const jobName = computed(() => job.data?.name ?? name.value);
const tab = useQueryState<JobTab>("tab", "candidates", JOB_TABS);

const canEdit = canWrite(DocType.JOB_OPENING);
const {
	open: editing,
	loaded: editLoaded,
	tab: editTab,
	component: JobFormDialog,
	show: edit,
} = useJobFormDialog();
// A link can open the job form on a tab: `?edit=stages` (the Candidate page uses it
// for a job without stages). The tab's key or its name as shown works, in any case and
// with spaces, hyphens or underscores (`?edit=application`, `?edit=application form`).
// Any other value opens Details. The parameter is removed once the form is open.
const EDIT_TABS: Record<string, JobFormTab> = {
	details: "details",
	description: "description",
	stages: "stages",
	application: "application",
	"application form": "application",
	assignment: "assignment",
};
function tabFromQuery(value: unknown): JobFormTab {
	const key = String(value ?? "")
		.trim()
		.toLowerCase()
		.replace(/[\s_-]+/g, " ");
	return EDIT_TABS[key] ?? "details";
}
watch(
	() => route.query.edit,
	(value) => {
		if (value == null || !canEdit) return;
		edit(tabFromQuery(value));
		const query = { ...route.query };
		delete query.edit;
		router.replace({ query });
	},
	{ immediate: true }
);
const canAddCandidate = canCreate(DocType.JOB_APPLICANT);

function moveTo(newName: string) {
	if (newName !== name.value)
		router.replace({ name: "Job", params: { name: newName }, query: route.query });
}

const RENAME_CHECK_DELAYS_MS = [2000, 5000, 10000];
let renameChecks: number[] = [];
function stopRenameChecks() {
	renameChecks.forEach((timer) => window.clearTimeout(timer));
	renameChecks = [];
}

function saved(savedName: string) {
	moveTo(savedName);
	refreshAll();
	stopRenameChecks();
	if (savedName !== name.value) return;
	renameChecks = RENAME_CHECK_DELAYS_MS.map((delay) =>
		window.setTimeout(() => {
			if (name.value === savedName) job.reload();
		}, delay)
	);
}

watch(
	() => job.data?.name,
	(newName) => newName && moveTo(newName)
);
watch(name, stopRenameChecks);
onBeforeUnmount(stopRenameChecks);

const title = computed(() => job.data?.title ?? jobName.value);
const meta = computed(() => {
	const data = job.data;
	if (!data) return [];
	return [
		{ icon: "lucide-building-2", text: data.department },
		{ icon: "lucide-map-pin", text: placeLabel(data.location, data.work_mode) },
		{ icon: "lucide-clock", text: data.employment_type },
	].filter((item) => item.text);
});
const opened = computed(() => {
	const data = job.data;
	if (!data) return null;
	const days = `${data.days_open} ${data.days_open === 1 ? "day" : "days"} open`;
	return { date: `Opened ${shortDate(data.opened_on)}`, days };
});

const candidatesRoute = computed(() => ({ name: "Candidates", query: { job: jobName.value } }));

const careers = computed(() => (job.data?.state === JobState.OPEN ? job.data.careers : null));

async function copyReferralLink() {
	const data = careers.value;
	if (!data?.referral_parameter) return;
	if (!data.employee) {
		showError(
			"You have no active Employee record, so the careers site cannot credit a referral to you. Ask HR to link your user to your Employee record.",
			"No referral link"
		);
		return;
	}
	const url = new URL(data.url);
	url.searchParams.set(data.referral_parameter, data.employee);
	if (await copyText(url.toString())) toast.success("Your referral link is copied");
	else showError(`Could not copy. The link is ${url}`, "Could not copy");
}

const moreActions = computed(() => [
	...(careers.value?.referral_parameter
		? [{ label: "Copy my referral link", icon: "lucide-link-2", onClick: copyReferralLink }]
		: []),
	{
		label: "View in Candidates",
		icon: "lucide-users",
		onClick: () => router.push(candidatesRoute.value),
	},
	{
		label: "Open in Desk",
		icon: "lucide-external-link",
		onClick: () => window.open(deskUrl(DocType.JOB_OPENING, jobName.value), "_blank"),
	},
]);
</script>

<template>
	<PageHeader>
		<Breadcrumbs
			:items="[
				{ label: 'Jobs', route: { name: 'Jobs' } },
				{ label: title, route: { name: 'Job', params: { name: jobName } } },
			]"
		/>
		<div v-if="job.data" class="flex items-center gap-2">
			<Button
				v-if="careers"
				icon-left="lucide-external-link"
				label="Careers page"
				:href="careers.url"
			/>
			<Button v-if="canEdit" icon-left="lucide-pencil" label="Edit" @click="edit()" />
			<AddCandidateMenu v-if="canAddCandidate" :job="jobName" @added="refreshAll()" />
			<Dropdown :options="moreActions" align="end">
				<Button icon="lucide-ellipsis" aria-label="More actions" />
			</Dropdown>
		</div>
	</PageHeader>

	<div v-if="job.pending" class="flex flex-1 items-center justify-center">
		<Spinner class="size-5 text-ink-gray-5" aria-label="Loading the job" />
	</div>
	<PageMessage
		v-else-if="!job.data"
		icon="lucide-briefcase"
		title="Could not open this job"
		:description="job.error?.message ?? 'The job does not exist, or you cannot see it.'"
	>
		<Button label="Back to Jobs" :route="{ name: 'Jobs' }" />
	</PageMessage>

	<template v-else>
		<div class="flex shrink-0 flex-col gap-2 px-5 pt-5">
			<div class="flex min-w-0 flex-wrap items-center gap-2.5">
				<h1 class="truncate text-xl font-semibold text-ink-gray-9">{{ title }}</h1>
				<Badge
					:theme="JOB_STATES[job.data.state].theme"
					:label="JOB_STATES[job.data.state].label"
				/>
				<button
					v-if="job.data.job_type"
					type="button"
					class="rounded-full"
					:aria-label="`${job.data.job_type} job. Open the Posting tab`"
					@click="tab = 'posting'"
				>
					<JobTypeBadge :type="job.data.job_type" />
				</button>
				<Badge
					v-if="job.data.priority"
					:theme="JOB_PRIORITIES[job.data.priority] ?? 'gray'"
					:label="`${job.data.priority} priority`"
				/>
			</div>
			<p class="flex flex-wrap items-center gap-x-3.5 gap-y-1 text-sm text-ink-gray-6">
				<span v-for="item in meta" :key="item.icon" class="flex items-center gap-1.5">
					<span :class="item.icon" class="size-3.5 text-ink-gray-5" aria-hidden="true" />
					{{ item.text }}
				</span>
				<span v-if="opened" class="flex items-center gap-1.5">
					<span class="lucide-calendar size-3.5 text-ink-gray-5" aria-hidden="true" />
					{{ opened.date }} ·
					<span class="text-ink-gray-8">{{ opened.days }}</span>
				</span>
			</p>
		</div>

		<Tabs v-model="tab" class="flex min-h-0 flex-1 flex-col">
			<TabList class="mt-2 shrink-0 px-5">
				<TabTrigger value="candidates" label="Candidates">
					<template v-if="job.data.summary.active != null" #suffix>
						<Badge :label="job.data.summary.active" class="tabular-nums" />
					</template>
				</TabTrigger>
				<TabTrigger value="plan" label="Hiring plan" />
				<TabTrigger value="posting" label="Posting" />
			</TabList>

			<TabPanel value="candidates" :class="PANEL">
				<div class="shrink-0 px-5 pt-4">
					<JobSummary :job="job.data" />
				</div>
				<CandidatesTab :job="jobName" :refresh-job="job.reload" />
			</TabPanel>
			<TabPanel value="plan" :class="[PANEL, 'overflow-y-auto']">
				<PlanTab :job="job.data" :can-edit="canEdit" />
			</TabPanel>
			<TabPanel value="posting" :class="[PANEL, 'overflow-y-auto']">
				<PostingTab :job="job.data" :can-edit="canEdit" @edit="edit('description')" />
			</TabPanel>
		</Tabs>
	</template>

	<JobFormDialog
		v-if="canEdit && editLoaded"
		v-model:open="editing"
		:job="jobName"
		:initial-tab="editTab"
		:title="title"
		@saved="saved"
	/>
</template>
