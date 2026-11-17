<script setup lang="ts">
import { computed, ref } from "vue";
import { Button, Dropdown, toast } from "frappe-ui";
import AddCandidateDialog from "./AddCandidateDialog.vue";
import UploadResumesDialog from "./UploadResumesDialog.vue";
import ImportCandidatesDialog from "./ImportCandidatesDialog.vue";
import TalentPoolDialog from "./TalentPoolDialog.vue";
import ReferralRequestDialog from "./ReferralRequestDialog.vue";
import { DocType } from "../../../constants";
import { canWrite } from "../../../data/boot";
import { copyText } from "../../../data/clipboard";
import { showError } from "../../../data/notify";
import { useAddContext } from "../../../data/sourcing";

/**
 * The Add candidate menu (the design's "Add candidate · Menu"). Opened from a job, it
 * offers every flow; without a job (the Candidates page with no job picked), the add
 * dialogs ask for the job, and the flows that need one (talent pool, links,
 * referrals) are left out.
 */
const props = defineProps<{ job: string | null }>();
const emit = defineEmits<{ added: [] }>();

const context = useAddContext(() => props.job);
const dialog = ref<"manual" | "upload" | "import" | "pool" | "refer" | null>(null);
function show(name: NonNullable<typeof dialog.value>) {
	dialog.value = name;
}
const isOpen = (name: NonNullable<typeof dialog.value>) =>
	computed({
		get: () => dialog.value === name,
		set: (value: boolean) => {
			if (!value && dialog.value === name) dialog.value = null;
		},
	});
const manualOpen = isOpen("manual");
const uploadOpen = isOpen("upload");
const importOpen = isOpen("import");
const poolOpen = isOpen("pool");
const referOpen = isOpen("refer");

async function copyApplicationLink() {
	const url = context.data?.careers_url;
	if (!url) return;
	if (await copyText(url)) toast.success("Application link copied");
	else showError(`Could not copy. The link is ${url}`, "Could not copy");
}

const options = computed(() => {
	const data = context.data;
	const adding = [
		{
			label: "Add a candidate",
			description: "Upload a resume to fill it in, or type it",
			icon: "lucide-user-plus",
			onClick: () => show("manual"),
		},
		{
			label: "Upload resumes",
			description: "PDF or DOCX, details filled in",
			icon: "lucide-files",
			onClick: () => show("upload"),
		},
		{
			label: "Import from spreadsheet",
			description: "Bulk add from a CSV or Excel file",
			icon: "lucide-sheet",
			onClick: () => show("import"),
		},
		...(props.job
			? [
					{
						label: "Add from talent pool",
						description: "Past applicants and referrals",
						icon: "lucide-users",
						onClick: () => show("pool"),
					},
			  ]
			: []),
	];
	const sharing = [
		...(data?.careers_url
			? [
					{
						label: "Copy application link",
						icon: "lucide-link",
						onClick: copyApplicationLink,
					},
			  ]
			: []),
		...(data?.referral_parameter && data.open && canWrite(DocType.JOB_OPENING)
			? [
					{
						label: "Ask the team for referrals",
						icon: "lucide-megaphone",
						onClick: () => show("refer"),
					},
			  ]
			: []),
	];
	return [
		{ group: data ? `Add to ${data.title}` : "Add candidates", options: adding },
		...(sharing.length ? [{ group: "Share", hideLabel: true, options: sharing }] : []),
	];
});

// A closed job takes no candidates.
const disabled = computed(() => Boolean(props.job && context.data && !context.data.open));
</script>

<template>
	<!-- A disabled trigger inside the Dropdown still opens the menu, so a closed job
	     gets the button alone. -->
	<Button
		v-if="disabled"
		variant="solid"
		icon-left="lucide-plus"
		label="Add candidate"
		disabled
		title="This job is not open, so it takes no new candidates"
	/>
	<Dropdown v-else :options="options" align="end">
		<Button variant="solid" icon-left="lucide-plus" label="Add candidate" />
	</Dropdown>

	<AddCandidateDialog v-model:open="manualOpen" :job="job" @added="emit('added')" />
	<UploadResumesDialog v-model:open="uploadOpen" :job="job" @added="emit('added')" />
	<ImportCandidatesDialog v-model:open="importOpen" :job="job" @added="emit('added')" />
	<TalentPoolDialog v-if="job" v-model:open="poolOpen" :job="job" @added="emit('added')" />
	<ReferralRequestDialog v-if="context.data" v-model:open="referOpen" :context="context.data" />
</template>
