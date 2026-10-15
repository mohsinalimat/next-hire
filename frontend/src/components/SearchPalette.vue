<script setup lang="ts">
import { computed, ref } from "vue";
import { Avatar, call, debounce, Spinner } from "frappe-ui";
import {
	CommandPalette,
	CommandPaletteEmpty,
	CommandPaletteGroup,
	CommandPaletteInput,
	CommandPaletteItem,
	CommandPaletteList,
} from "frappe-ui/experimental";
import { DocType, type DocTypeName } from "../constants";
import { canRead } from "../data/boot";
import { showError } from "../data/notify";
import { deskUrl } from "../data/desk";
import StatusBadge from "./StatusBadge.vue";

interface CandidateResult {
	name: string;
	applicant_name: string;
	email_id: string | null;
	designation: string | null;
	status: string;
}

interface JobResult {
	name: string;
	job_title: string;
	department: string | null;
	status: string;
}

const MIN_QUERY_LENGTH = 2;
const LIMIT = 8;

const open = defineModel<boolean>("open", { default: false });
const query = ref("");
const loading = ref(false);
const candidates = ref<CandidateResult[]>([]);
const jobs = ref<JobResult[]>([]);

function getList<T>(
	doctype: DocTypeName,
	fields: string[],
	orFilters: Record<string, unknown>
): Promise<T[]> {
	if (!canRead(doctype)) return Promise.resolve([]);
	return call("frappe.client.get_list", {
		doctype,
		fields,
		or_filters: orFilters,
		order_by: "modified desc",
		limit_page_length: LIMIT,
	});
}

let latest = 0;
const runSearch = debounce(async (text: string) => {
	if (text !== query.value.trim()) return;
	const run = ++latest;
	const pattern = `%${text}%`;
	loading.value = true;
	try {
		const [candidateRows, jobRows] = await Promise.all([
			getList<CandidateResult>(
				DocType.JOB_APPLICANT,
				["name", "applicant_name", "email_id", "designation", "status"],
				{
					applicant_name: ["like", pattern],
					email_id: ["like", pattern],
				}
			),
			getList<JobResult>(
				DocType.JOB_OPENING,
				["name", "job_title", "department", "status"],
				{
					job_title: ["like", pattern],
				}
			),
		]);
		// Drop a reply that a newer search has replaced.
		if (run !== latest) return;
		candidates.value = candidateRows;
		jobs.value = jobRows;
	} catch (error) {
		if (run !== latest) return;
		candidates.value = [];
		jobs.value = [];
		showError(error, "Search failed. Try again.");
	} finally {
		if (run === latest) loading.value = false;
	}
}, 250);

function clearResults() {
	latest++;
	loading.value = false;
	candidates.value = [];
	jobs.value = [];
}

function onQuery(text: string) {
	query.value = text;
	if (text.trim().length >= MIN_QUERY_LENGTH) {
		runSearch(text.trim());
	} else {
		clearResults();
	}
}

const searching = computed(() => loading.value && !candidates.value.length && !jobs.value.length);

function candidateMeta(candidate: CandidateResult): string {
	return [candidate.email_id, candidate.designation].filter(Boolean).join(" · ");
}

// A click follows the row's link, which opens Desk in a new tab. A pick with the
// keyboard (Enter) does the same here. Values are "<doctype>|<name>".
function openPicked(value: unknown, event: { detail?: { originalEvent?: Event } }) {
	if (event.detail?.originalEvent instanceof MouseEvent) return;
	const [doctype, ...name] = String(value).split("|");
	window.open(deskUrl(doctype, name.join("|")), "_blank", "noopener");
}
</script>

<template>
	<CommandPalette
		v-model:open="open"
		title="Search candidates and jobs"
		:filterable="false"
		:query="query"
		@select="openPicked"
		@update:query="onQuery"
	>
		<CommandPaletteInput placeholder="Search candidates by name or email, or jobs by title">
			<template #suffix>
				<Spinner
					v-if="loading && !searching"
					size="sm"
					class="text-ink-gray-5"
					aria-label="Searching"
				/>
			</template>
		</CommandPaletteInput>

		<CommandPaletteList>
			<CommandPaletteGroup v-if="candidates.length" label="Candidates">
				<CommandPaletteItem
					v-for="candidate in candidates"
					:key="candidate.name"
					:value="`${DocType.JOB_APPLICANT}|${candidate.name}`"
					:label="candidate.applicant_name"
					as="a"
					:href="deskUrl(DocType.JOB_APPLICANT, candidate.name)"
					target="_blank"
					rel="noopener"
				>
					<template #prefix>
						<Avatar
							class="mr-2.5 shrink-0"
							size="lg"
							:label="candidate.applicant_name"
						/>
					</template>
					<span class="flex min-w-0 flex-col gap-0.5">
						<span class="truncate text-base font-medium text-ink-gray-8">
							{{ candidate.applicant_name }}
						</span>
						<span
							v-if="candidateMeta(candidate)"
							class="truncate text-xs font-normal text-ink-gray-5"
						>
							{{ candidateMeta(candidate) }}
						</span>
					</span>
					<template #suffix>
						<StatusBadge :doctype="DocType.JOB_APPLICANT" :status="candidate.status" />
					</template>
				</CommandPaletteItem>
			</CommandPaletteGroup>

			<CommandPaletteGroup v-if="jobs.length" label="Jobs">
				<CommandPaletteItem
					v-for="job in jobs"
					:key="job.name"
					:value="`${DocType.JOB_OPENING}|${job.name}`"
					:label="job.job_title"
					as="a"
					:href="deskUrl(DocType.JOB_OPENING, job.name)"
					target="_blank"
					rel="noopener"
				>
					<template #prefix>
						<span
							class="mr-2.5 flex size-7 shrink-0 items-center justify-center rounded-full bg-surface-gray-2"
							aria-hidden="true"
						>
							<span class="lucide-briefcase size-4 text-ink-gray-6" />
						</span>
					</template>
					<span class="flex min-w-0 flex-col gap-0.5">
						<span class="truncate text-base font-medium text-ink-gray-8">{{
							job.job_title
						}}</span>
						<span
							v-if="job.department"
							class="truncate text-xs font-normal text-ink-gray-5"
						>
							{{ job.department }}
						</span>
					</span>
					<template #suffix>
						<StatusBadge :doctype="DocType.JOB_OPENING" :status="job.status" />
					</template>
				</CommandPaletteItem>
			</CommandPaletteGroup>
		</CommandPaletteList>

		<CommandPaletteEmpty>
			<template v-if="query.trim().length < MIN_QUERY_LENGTH">
				Type at least 2 letters to search.
			</template>
			<span
				v-else-if="searching"
				class="flex items-center justify-center gap-2 text-ink-gray-5"
				role="status"
			>
				<Spinner size="sm" />
				Searching…
			</span>
			<template v-else>No candidates or jobs match "{{ query.trim() }}".</template>
		</CommandPaletteEmpty>
	</CommandPalette>
</template>
