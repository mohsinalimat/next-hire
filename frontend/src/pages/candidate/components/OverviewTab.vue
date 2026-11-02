<script setup lang="ts">
import { computed, ref, watch } from "vue";
import {
	Button,
	call,
	Dialog,
	Dropdown,
	FileUploader,
	Spinner,
	TextInput,
	toast,
} from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import StatusBadge from "../../../components/StatusBadge.vue";
import AvatarRow from "./AvatarRow.vue";
import { DocType } from "../../../constants";
import { openRecord } from "../../../data/recordDialog";
import { refreshAll } from "../../../data/call";
import { showError } from "../../../data/notify";
import { interviewRoute } from "../../../data/interviews";
import { daysAgo, parseDate, shortDate, timeRange } from "../../../data/format";
import { nextInterview, type Candidate, type Interviews } from "../utils/api";

const props = defineProps<{
	candidate: Candidate;
	interviews: Interviews | null;
}>();

const next = computed(() => nextInterview(props.interviews?.interviews));
const when = computed(() => {
	if (!next.value?.date) return "";
	const days = -daysAgo(next.value.date);
	const relative = days === 0 ? "Today" : days === 1 ? "Tomorrow" : `In ${days} days`;
	const weekday = parseDate(next.value.date).toLocaleDateString(undefined, { weekday: "short" });
	return [weekday, timeRange(next.value.from_time, next.value.to_time), relative]
		.filter(Boolean)
		.join(" · ");
});
const tile = computed(() => {
	if (!next.value?.date) return null;
	const date = parseDate(next.value.date);
	return {
		month: date.toLocaleDateString(undefined, { month: "short" }).toUpperCase(),
		day: String(date.getDate()).padStart(2, "0"),
	};
});

// A PDF resume shows inline. Other files open in a new tab.
const resumePreview = computed(() => {
	const url = props.candidate.resume_attachment;
	return url && /\.pdf$/i.test(url) ? url : null;
});

// A resume link without a file (a spreadsheet import) shows inline when it can:
// a Google Drive file or Google Doc through Google's own preview page, which shows it to
// whoever Google lets open it, and an https link to a PDF as it is. Nothing is
// downloaded or stored. Any other link opens in a new tab.
const GOOGLE_FILE =
	/^https:\/\/(drive|docs)\.google\.com\/(?:file|document|presentation|spreadsheets)\/d\/([\w-]+)/;
const GOOGLE_OPEN = /^https:\/\/drive\.google\.com\/(?:open|uc)\?(?:.*&)?id=([\w-]+)/;
// Google's preview page is a web page, so it runs sandboxed. A PDF is shown by the
// browser's own viewer, which Chrome refuses inside a sandboxed frame; being on another
// site, it cannot reach this page either way.
const linkPreview = computed<{ url: string; sandbox: boolean } | null>(() => {
	const link = props.candidate.resume_link?.trim();
	if (props.candidate.resume_attachment || !link) return null;
	const file = link.match(GOOGLE_FILE);
	if (file)
		return {
			url: link.slice(0, link.indexOf(file[2]) + file[2].length) + "/preview",
			sandbox: true,
		};
	const open = link.match(GOOGLE_OPEN);
	if (open) return { url: `https://drive.google.com/file/d/${open[1]}/preview`, sandbox: true };
	return /^https:\/\/[^?#]+\.pdf(?:[?#].*)?$/i.test(link) ? { url: link, sandbox: false } : null;
});
// The attached file can be gone (deleted, or its storage moved): check it before the
// preview shows, so the tab never embeds the server's "Not Found" page. Only the
// status is read; the download is cancelled. Only a 404 or 410 counts as missing: an
// external file the browser may not probe (CORS) can still open, so it stays unknown.
const resumeFile = ref<"checking" | "found" | "missing" | "unknown" | null>(null);
const MISSING_STATUSES = [404, 410];
watch(
	() => props.candidate.resume_attachment,
	async (url) => {
		if (!url) return (resumeFile.value = null);
		resumeFile.value = "checking";
		const controller = new AbortController();
		try {
			const response = await fetch(url, { signal: controller.signal });
			if (url !== props.candidate.resume_attachment) return;
			resumeFile.value = response.ok
				? "found"
				: MISSING_STATUSES.includes(response.status)
				? "missing"
				: "unknown";
		} catch {
			if (url === props.candidate.resume_attachment) resumeFile.value = "unknown";
		} finally {
			controller.abort();
		}
	},
	{ immediate: true }
);
// "Open resume": not for a missing file, nor a resume link that is the same address.
const resumeUrl = computed(() => {
	const { resume_attachment: file, resume_link: link } = props.candidate;
	if (resumeFile.value !== "missing") return file || link;
	return link && link !== file ? link : null;
});
const offers = computed(() => props.interviews?.offers ?? []);

const RESUME_TYPES = ".pdf,.doc,.docx,.odt,.rtf,.txt";
const canEditFile = computed(() => props.candidate.editable.includes("resume_attachment"));
const canEditLink = computed(() => props.candidate.editable.includes("resume_link"));
const savingResume = ref(false);
async function setResume(
	fieldname: "resume_attachment" | "resume_link",
	value: string | null,
	done: string
) {
	savingResume.value = true;
	try {
		await call("frappe.client.set_value", {
			doctype: DocType.JOB_APPLICANT,
			name: props.candidate.name,
			fieldname,
			value,
		});
		toast.success(done);
		refreshAll();
		return true;
	} catch (error) {
		showError(error, "Could not change the resume");
		return false;
	} finally {
		savingResume.value = false;
	}
}
function useAsResume(file: { file_url?: string }) {
	if (!file.file_url) return;
	setResume(
		"resume_attachment",
		file.file_url,
		"Resume added. Its skills and match update in a minute."
	);
}

// Resume link: a dialog with the address.
const linkOpen = ref(false);
const linkText = ref("");
const linkValid = computed(() => {
	const text = linkText.value.trim();
	if (!text) return false;
	try {
		return ["http:", "https:"].includes(new URL(text).protocol);
	} catch {
		return false;
	}
});
function editLink() {
	linkText.value = props.candidate.resume_link ?? "";
	linkOpen.value = true;
}
async function saveLink() {
	if (await setResume("resume_link", linkText.value.trim(), "Resume link saved"))
		linkOpen.value = false;
}

const removing = ref<"resume_attachment" | "resume_link" | null>(null);
const REMOVE_TEXT = {
	resume_attachment: {
		title: "Remove the resume file?",
		message:
			"The file stays in the Documents tab, but it is no longer the candidate's resume.",
		done: "Resume file removed",
	},
	resume_link: {
		title: "Remove the resume link?",
		message: "The candidate keeps their attached resume file, if they have one.",
		done: "Resume link removed",
	},
};
const removeOpen = computed({
	get: () => removing.value !== null,
	set: (open: boolean) => {
		if (!open && !savingResume.value) removing.value = null;
	},
});
async function remove() {
	const field = removing.value;
	if (field && (await setResume(field, null, REMOVE_TEXT[field].done))) removing.value = null;
}

function resumeMenu(openFileSelector: () => void) {
	const file = props.candidate.resume_attachment;
	const link = props.candidate.resume_link;
	return [
		...(canEditFile.value
			? [
					{
						label: file ? "Replace resume file" : "Upload resume file",
						icon: "lucide-upload",
						onClick: openFileSelector,
					},
			  ]
			: []),
		...(canEditLink.value
			? [
					{
						label: link ? "Edit resume link" : "Add resume link",
						icon: "lucide-link",
						onClick: editLink,
					},
			  ]
			: []),
		...(canEditFile.value && file
			? [
					{
						label: "Remove resume file",
						icon: "lucide-trash-2",
						onClick: () => (removing.value = "resume_attachment"),
					},
			  ]
			: []),
		...(canEditLink.value && link
			? [
					{
						label: "Remove resume link",
						icon: "lucide-unlink",
						onClick: () => (removing.value = "resume_link"),
					},
			  ]
			: []),
	];
}
</script>

<template>
	<div class="flex flex-col gap-4">
		<h2 class="text-lg font-medium text-ink-gray-9">Overview</h2>

		<section
			v-if="next && tile"
			class="flex flex-wrap items-start gap-3 rounded-4 bg-surface-blue-1 px-4 py-3.5"
		>
			<span
				class="flex h-11 w-10 shrink-0 flex-col items-center justify-center rounded-4 border border-outline-gray-2 bg-surface-base"
				aria-hidden="true"
			>
				<span class="text-2xs font-medium text-ink-red-5">{{ tile.month }}</span>
				<span class="text-xl font-semibold text-ink-gray-9">{{ tile.day }}</span>
			</span>
			<div class="flex min-w-0 flex-1 flex-col gap-1">
				<span class="text-sm text-ink-gray-6">Upcoming interview</span>
				<span class="text-base font-medium text-ink-gray-9">{{
					next.title || "Interview"
				}}</span>
				<span class="text-sm text-ink-gray-7">{{ when }}</span>
				<AvatarRow v-if="next.panel.length" :people="next.panel" class="mt-1" />
			</div>
			<Button label="Open interview" :route="interviewRoute(next.name, next.date)" />
		</section>

		<div class="grid grid-cols-[repeat(auto-fit,minmax(min(100%,18.75rem),1fr))] gap-4">
			<SectionCard title="About">
				<p
					v-if="candidate.cover_letter"
					class="whitespace-pre-line text-p-base text-ink-gray-7"
				>
					{{ candidate.cover_letter }}
				</p>
				<p v-else class="text-ink-gray-5">No cover letter.</p>
			</SectionCard>

			<SectionCard v-if="offers.length" title="Offers">
				<ul class="flex flex-col divide-y divide-outline-gray-1">
					<li
						v-for="offer in offers"
						:key="offer.name"
						class="flex items-center justify-between gap-2 py-2 first:pt-0"
					>
						<button
							type="button"
							class="flex min-w-0 flex-col text-left hover:underline"
							@click="openRecord(DocType.JOB_OFFER, offer.name)"
						>
							<span class="truncate text-ink-gray-9">{{
								offer.designation || offer.name
							}}</span>
							<span class="text-xs text-ink-gray-5">{{
								offer.offer_date
									? `Offered ${shortDate(offer.offer_date)}`
									: "Draft"
							}}</span>
						</button>
						<StatusBadge :doctype="DocType.JOB_OFFER" :status="offer.status" />
					</li>
				</ul>
			</SectionCard>
		</div>

		<SectionCard title="Resume">
			<template
				v-if="(resumeUrl && resumeFile !== 'checking') || canEditFile || canEditLink"
				#actions
			>
				<Button
					v-if="resumeUrl && resumeFile !== 'checking'"
					icon-right="lucide-arrow-up-right"
					label="Open resume"
					:href="resumeUrl"
				/>
				<FileUploader
					v-if="canEditFile || canEditLink"
					:file-types="RESUME_TYPES"
					:upload-args="{
						doctype: DocType.JOB_APPLICANT,
						docname: candidate.name,
						private: true,
					}"
					@success="useAsResume"
					@failure="(error: unknown) => showError(error, 'Could not upload the resume')"
				>
					<template #default="{ uploading, openFileSelector }">
						<Dropdown :options="resumeMenu(openFileSelector)" align="end">
							<Button
								icon="lucide-ellipsis"
								aria-label="Change the resume"
								:loading="uploading || savingResume"
							/>
						</Dropdown>
					</template>
				</FileUploader>
			</template>
			<div v-if="resumeFile === 'checking'" class="flex justify-center py-10">
				<Spinner class="size-5 text-ink-gray-5" aria-label="Loading the resume" />
			</div>
			<p v-else-if="resumeFile === 'missing'" class="text-ink-gray-5">
				The resume file could not be found. It may have been moved or deleted;
				{{
					canEditFile
						? "replace it from the menu above."
						: "ask someone who can edit the candidate to attach it again."
				}}
			</p>
			<iframe
				v-else-if="resumePreview"
				:src="resumePreview"
				:title="`Resume of ${candidate.applicant_name}`"
				class="h-[45rem] w-full rounded-4 border border-outline-gray-1"
			/>
			<div v-else-if="linkPreview" class="flex flex-col gap-2">
				<p class="text-p-sm text-ink-gray-5">
					Shown from the resume link, not stored with the candidate. If it does not show,
					the link may need access: use Open resume.
				</p>
				<iframe
					v-if="linkPreview.sandbox"
					:src="linkPreview.url"
					:title="`Resume of ${candidate.applicant_name}`"
					class="h-[45rem] w-full rounded-4 border border-outline-gray-1"
					referrerpolicy="no-referrer"
					sandbox="allow-scripts allow-same-origin allow-popups"
				/>
				<iframe
					v-else
					:src="linkPreview.url"
					:title="`Resume of ${candidate.applicant_name}`"
					class="h-[45rem] w-full rounded-4 border border-outline-gray-1"
					referrerpolicy="no-referrer"
				/>
			</div>
			<p
				v-else-if="candidate.resume_attachment || candidate.resume_link"
				class="text-ink-gray-5"
			>
				The resume opens in a new tab.
			</p>
			<div v-else class="flex flex-wrap items-center gap-3">
				<p class="text-ink-gray-5">No resume attached.</p>
				<FileUploader
					v-if="canEditFile"
					:file-types="RESUME_TYPES"
					:upload-args="{
						doctype: DocType.JOB_APPLICANT,
						docname: candidate.name,
						private: true,
					}"
					@success="useAsResume"
					@failure="(error: unknown) => showError(error, 'Could not upload the resume')"
				>
					<template #default="{ uploading, progress, openFileSelector }">
						<Button
							icon-left="lucide-upload"
							:label="uploading ? `Uploading ${progress}%` : 'Upload resume'"
							:loading="uploading || savingResume"
							@click="openFileSelector"
						/>
					</template>
				</FileUploader>
			</div>
		</SectionCard>

		<Dialog v-model:open="linkOpen" title="Resume link" :dismissible="!savingResume">
			<Dialog.Description class="-mt-2 mb-3 text-p-base text-ink-gray-6">
				A link to the resume on another site, such as Google Drive. It opens from here; the
				file is not stored with the candidate.
			</Dialog.Description>
			<TextInput
				v-model="linkText"
				type="url"
				placeholder="https://"
				aria-label="Resume link"
				@keydown.enter="linkValid && saveLink()"
			/>
			<template #actions>
				<div class="flex justify-end gap-2">
					<Button label="Cancel" :disabled="savingResume" @click="linkOpen = false" />
					<Button
						variant="solid"
						label="Save"
						:loading="savingResume"
						:disabled="!linkValid"
						@click="saveLink"
					/>
				</div>
			</template>
		</Dialog>

		<Dialog
			v-model:open="removeOpen"
			:title="removing ? REMOVE_TEXT[removing].title : ''"
			:dismissible="!savingResume"
		>
			<Dialog.Description class="-mt-2 text-p-base text-ink-gray-6">
				{{ removing ? REMOVE_TEXT[removing].message : "" }}
			</Dialog.Description>
			<template #actions>
				<div class="flex justify-end gap-2">
					<Button label="Keep it" :disabled="savingResume" @click="removeOpen = false" />
					<Button
						variant="solid"
						theme="red"
						label="Remove"
						:loading="savingResume"
						@click="remove"
					/>
				</div>
			</template>
		</Dialog>
	</div>
</template>
