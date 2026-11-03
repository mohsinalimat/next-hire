<script setup lang="ts">
import { computed, ref } from "vue";
import { Button, call, DateTimePicker, Dialog, Textarea, toast } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import SettingsField from "../../../components/settings/SettingsField.vue";
import { DocType } from "../../../constants";
import { refreshAll } from "../../../data/call";
import { shortDate, siteNow, timeLabel } from "../../../data/format";
import { showError } from "../../../data/notify";
import type { Candidate } from "../utils/api";

const props = defineProps<{ candidate: Candidate }>();

const FIELDS = {
	deadline: "custom_nh_assignment_deadline",
	links: "custom_nh_assignment_link",
} as const;

const assignment = computed(() => props.candidate.assignment);
const editable = computed(() =>
	Object.values(FIELDS).filter((field) => props.candidate.editable.includes(field))
);
const canEdit = computed(() => editable.value.length > 0);
const isEmpty = computed(() => !assignment.value.deadline && !assignment.value.links.length);
// The deadline is a Datetime on the site's clock: compare its date and time with the
// site's now, so a deadline earlier today already shows as late.
const due = computed(() => {
	const deadline = assignment.value.deadline;
	if (!deadline) return null;
	const day = deadline.slice(0, 10);
	const time = deadline.slice(11, 16);
	const [hours = 0, minutes = 0] = time.split(":").map(Number);
	const now = siteNow();
	const late = day < now.date || (day === now.date && hours * 60 + minutes <= now.minutes);
	const when =
		day === now.date ? `today${time ? ` at ${timeLabel(time)}` : ""}` : shortDate(day);
	return { label: late ? `Was due ${when}` : `Due ${when}`, late };
});

/** A site file's name from its URL. A name with a bare "%" cannot be decoded: show it as it is. */
function fileName(url: string): string {
	const name = url.split("/").pop() || url;
	try {
		return decodeURIComponent(name);
	} catch {
		return name;
	}
}

function lineOf(line: string): { href: string | null; label: string; file: boolean } {
	if (line.startsWith("/")) return { href: line, label: fileName(line), file: true };
	if (/^[a-z][a-z0-9+.-]*:/i.test(line))
		return { href: line, label: line.replace(/^https?:\/\//i, ""), file: false };
	return { href: null, label: line, file: false };
}
const lines = computed(() => assignment.value.links.map(lineOf));

const open = ref(false);
const saving = ref(false);
const draft = ref({ deadline: "", links: "" });
function edit() {
	draft.value = {
		deadline: assignment.value.deadline ?? "",
		links: assignment.value.links.join("\n"),
	};
	open.value = true;
}

async function save() {
	const values: Record<string, string | null> = {};
	if (editable.value.includes(FIELDS.deadline))
		values[FIELDS.deadline] = draft.value.deadline || null;
	if (editable.value.includes(FIELDS.links))
		values[FIELDS.links] = draft.value.links.trim() || null;
	saving.value = true;
	try {
		await call("frappe.client.set_value", {
			doctype: DocType.JOB_APPLICANT,
			name: props.candidate.name,
			fieldname: values,
		});
		toast.success("Assignment saved");
		open.value = false;
		refreshAll();
	} catch (error) {
		showError(error, "Could not save the assignment");
	} finally {
		saving.value = false;
	}
}
</script>

<template>
	<SectionCard title="Assignment">
		<template v-if="canEdit" #actions>
			<Button
				:icon-left="isEmpty ? 'lucide-plus' : 'lucide-pencil'"
				:label="isEmpty ? 'Add' : 'Edit'"
				@click="edit"
			/>
		</template>
		<div class="flex flex-col gap-3">
			<span
				v-if="due"
				class="text-p-sm"
				:class="due.late ? 'text-ink-red-6' : 'text-ink-gray-6'"
				>{{ due.label }}</span
			>
			<ul v-if="lines.length" class="flex flex-col gap-1.5">
				<li
					v-for="(line, index) in lines"
					:key="index"
					class="flex min-w-0 items-center gap-2"
				>
					<span
						class="size-4 shrink-0 text-ink-gray-5"
						:class="line.file ? 'lucide-paperclip' : 'lucide-link'"
						aria-hidden="true"
					/>
					<a
						v-if="line.href"
						:href="line.href"
						target="_blank"
						rel="noopener noreferrer"
						class="truncate text-p-base text-ink-gray-8 hover:underline"
						:title="line.href"
						>{{ line.label }}</a
					>
					<span v-else class="text-p-base text-ink-gray-8">{{ line.label }}</span>
				</li>
			</ul>
			<p v-else class="text-ink-gray-5">No links yet.</p>
		</div>
	</SectionCard>

	<Dialog v-model:open="open" title="Assignment" size="xl" :dismissible="!saving">
		<div class="flex flex-col gap-4">
			<SettingsField
				v-if="editable.includes(FIELDS.deadline)"
				label="Deadline"
				description="Set when the candidate enters the assignment stage."
			>
				<DateTimePicker v-model="draft.deadline" placeholder="No deadline" clearable />
			</SettingsField>
			<SettingsField
				v-if="editable.includes(FIELDS.links)"
				label="Links"
				description="One per line, as the candidate sent them: a repository, a document, a video or a file."
			>
				<Textarea
					v-model="draft.links"
					:rows="4"
					placeholder="https://github.com/…"
					aria-label="Links"
				/>
			</SettingsField>
		</div>
		<template #actions>
			<div class="flex justify-end gap-2">
				<Button label="Cancel" :disabled="saving" @click="open = false" />
				<Button variant="solid" label="Save" :loading="saving" @click="save" />
			</div>
		</template>
	</Dialog>
</template>
