<script setup lang="ts">
import { computed, ref } from "vue";
import { Badge, call, debounce, toast } from "frappe-ui";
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
	} catch {
		if (run !== latest) return;
		candidates.value = [];
		jobs.value = [];
		toast.error("Search failed. Try again.");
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

function deskUrl(doctype: string, name: string) {
	return `/desk/${doctype}/${encodeURIComponent(name)}`;
}
</script>

<template>
	<CommandPalette
		v-model:open="open"
		title="Search candidates and jobs"
		:filterable="false"
		:query="query"
		@update:query="onQuery"
	>
		<CommandPaletteInput placeholder="Search candidates by name or email, or jobs by title" />

		<CommandPaletteList>
			<CommandPaletteGroup v-if="candidates.length" label="Candidates">
				<CommandPaletteItem
					v-for="candidate in candidates"
					:key="candidate.name"
					:value="candidate.name"
					:label="candidate.applicant_name"
					as="a"
					:href="deskUrl('job-applicant', candidate.name)"
				>
					<template #prefix>
						<span
							class="lucide-user-round size-4 text-ink-gray-6"
							aria-hidden="true"
						/>
					</template>
					<span class="flex min-w-0 flex-col">
						<span class="truncate text-ink-gray-8">{{
							candidate.applicant_name
						}}</span>
						<span class="truncate text-sm text-ink-gray-5">
							{{
								[candidate.email_id, candidate.designation]
									.filter(Boolean)
									.join(" · ")
							}}
						</span>
					</span>
					<template #suffix>
						<Badge :label="candidate.status" />
					</template>
				</CommandPaletteItem>
			</CommandPaletteGroup>

			<CommandPaletteGroup v-if="jobs.length" label="Jobs">
				<CommandPaletteItem
					v-for="job in jobs"
					:key="job.name"
					:value="job.name"
					:label="job.job_title"
					as="a"
					:href="deskUrl('job-opening', job.name)"
				>
					<template #prefix>
						<span class="lucide-inbox size-4 text-ink-gray-6" aria-hidden="true" />
					</template>
					<span class="flex min-w-0 flex-col">
						<span class="truncate text-ink-gray-8">{{ job.job_title }}</span>
						<span v-if="job.department" class="truncate text-sm text-ink-gray-5">{{
							job.department
						}}</span>
					</span>
					<template #suffix>
						<Badge :label="job.status" />
					</template>
				</CommandPaletteItem>
			</CommandPaletteGroup>
		</CommandPaletteList>

		<CommandPaletteEmpty>
			<template v-if="query.trim().length < MIN_QUERY_LENGTH"
				>Type at least 2 letters to search.</template
			>
			<template v-else-if="searching">Searching…</template>
			<template v-else>No candidates or jobs match "{{ query.trim() }}".</template>
		</CommandPaletteEmpty>
	</CommandPalette>
</template>
