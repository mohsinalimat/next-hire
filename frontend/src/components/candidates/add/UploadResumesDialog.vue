<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Avatar, Badge, Button, Dialog, Progress, Spinner, toast } from "frappe-ui";
import AddTargetFields from "./AddTargetFields.vue";
import { plural } from "../../../data/format";
import { errorMessage, showError } from "../../../data/notify";
import {
	MAX_RESUME_BYTES,
	MAX_RESUME_FILES,
	RESUME_TYPES,
	addInBatches,
	parseResume,
	splitName,
	uploadPrivate,
	useAddContext,
	newTarget,
	type AddTarget,
	type CandidateRow,
} from "../../../data/sourcing";

/**
 * Add many candidates from their resumes (the design's "Upload resumes"). Each file
 * uploads and is read; a resume with no email cannot be added, and one whose email is
 * already in the job is skipped.
 */
const props = defineProps<{ job: string | null }>();
const open = defineModel<boolean>("open", { default: false });
const emit = defineEmits<{ added: [] }>();

type Item = {
	id: number;
	file: File;
	state: "reading" | "ready" | "duplicate" | "no-email" | "error";
	row: CandidateRow | null;
	note: string;
};
const items = ref<Item[]>([]);
const target = ref<AddTarget>(blankTarget());
const context = useAddContext(() => target.value.job);
function blankTarget(): AddTarget {
	return newTarget(props.job);
}
watch(open, (isOpen) => {
	if (!isOpen) return;
	items.value = [];
	target.value = blankTarget();
});

// Files read at the same time.
const PARALLEL = 3;
let nextId = 0;
const fileInput = ref<HTMLInputElement | null>(null);
function pick(event: Event) {
	const input = event.target as HTMLInputElement;
	addFiles(Array.from(input.files ?? []));
	input.value = "";
}
function drop(event: DragEvent) {
	addFiles(Array.from(event.dataTransfer?.files ?? []));
}
function addFiles(files: File[]) {
	const room = MAX_RESUME_FILES - items.value.length;
	if (files.length > room)
		showError(`Add at most ${MAX_RESUME_FILES} resumes at a time.`, "Too many files");
	const fresh = files.slice(0, Math.max(room, 0)).map((file) => ({
		id: nextId++,
		file,
		state: "reading" as const,
		row: null,
		note: "",
	}));
	items.value = [...items.value, ...fresh];
	runQueue();
}

let running = 0;
function runQueue() {
	while (running < PARALLEL) {
		const item = items.value.find((row) => row.state === "reading" && !started.has(row.id));
		if (!item) return;
		started.add(item.id);
		running++;
		read(item.id).finally(() => {
			running--;
			runQueue();
		});
	}
}
const started = new Set<number>();

function update(id: number, change: Partial<Item>) {
	items.value = items.value.map((row) => (row.id === id ? { ...row, ...change } : row));
}

async function read(id: number) {
	const item = items.value.find((row) => row.id === id);
	if (!item) return;
	if (item.file.size > MAX_RESUME_BYTES) {
		update(id, { state: "error", note: "Larger than 10 MB" });
		return;
	}
	try {
		const url = await uploadPrivate(item.file);
		const parsed = await parseResume(url, target.value.job);
		const values = parsed.values;
		const email = values.email ?? "";
		const name = [values.first_name, values.last_name].filter(Boolean).join(" ");
		const row: CandidateRow = {
			...splitName(name || email.split("@")[0] || item.file.name),
			email,
			phone: values.phone,
			linkedin: values.linkedin,
			current_title: values.current_title,
			current_company: values.current_company,
			resume_url: url,
		};
		if (!email) update(id, { state: "no-email", row, note: "No email found in the resume" });
		else if (parsed.duplicate?.in_job)
			update(id, {
				state: "duplicate",
				row,
				note: `Already in this job · ${parsed.duplicate.in_job.stage ?? ""}`,
			});
		else
			update(id, {
				state: "ready",
				row,
				note: parsed.duplicate?.elsewhere.length
					? `Applied before for ${parsed.duplicate.elsewhere.join(", ")}`
					: "",
			});
	} catch (error) {
		update(id, { state: "error", note: errorMessage(error) || "Could not read it" });
	}
}

function remove(id: number) {
	items.value = items.value.filter((row) => row.id !== id);
}

const counts = computed(() => ({
	ready: items.value.filter((row) => row.state === "ready").length,
	reading: items.value.filter((row) => row.state === "reading").length,
	duplicate: items.value.filter((row) => row.state === "duplicate").length,
	blocked: items.value.filter((row) => row.state === "no-email" || row.state === "error").length,
}));
const summary = computed(() =>
	[
		plural(items.value.length, "file"),
		counts.value.ready && `${counts.value.ready} ready`,
		counts.value.reading && `${counts.value.reading} reading`,
		counts.value.duplicate && plural(counts.value.duplicate, "duplicate"),
		counts.value.blocked && `${counts.value.blocked} cannot be added`,
	]
		.filter(Boolean)
		.join(" · ")
);

const saving = ref(false);
const done = ref(0);
async function addAll() {
	const ready = items.value.filter((row) => row.state === "ready" && row.row);
	if (!ready.length || !target.value.job) return;
	saving.value = true;
	done.value = 0;
	try {
		const result = await addInBatches(
			target.value,
			ready.map((row) => row.row!),
			(count) => (done.value = count)
		);
		const added = new Set(result.added.map((row) => ready[row.index].id));
		for (const row of result.failed) {
			update(ready[row.index].id, { state: "error", note: row.error });
		}
		for (const row of result.skipped) {
			update(ready[row.index].id, { state: "duplicate", note: row.reason });
		}
		items.value = items.value.filter((row) => !added.has(row.id));
		if (result.added.length) {
			toast.success(`${plural(result.added.length, "candidate")} added`, {
				description: target.value.stage
					? `To ${target.value.stage} from resumes`
					: undefined,
			});
			emit("added");
		}
		if (!items.value.some((row) => row.state === "ready" || row.state === "error"))
			open.value = false;
	} catch (error) {
		showError(error, "Could not add the candidates");
	} finally {
		saving.value = false;
	}
}

const BADGES = {
	duplicate: { theme: "amber", label: "Duplicate" },
	"no-email": { theme: "red", label: "No email" },
	error: { theme: "red", label: "Error" },
} as const;
</script>

<template>
	<Dialog v-model:open="open" title="Upload resumes" size="2xl" :dismissible="!saving">
		<Dialog.Description class="-mt-2 mb-3 text-p-base text-ink-gray-6">
			{{ context.data?.title ? `${context.data.title} · ` : "" }}Each resume is read and
			becomes a candidate.
		</Dialog.Description>

		<div
			class="-mx-4 max-h-[min(40rem,calc(100dvh-16rem))] overflow-y-auto px-4 sm:-mx-6 sm:px-6"
		>
			<div class="flex flex-col gap-4">
				<div
					class="flex flex-col items-center gap-2 rounded-4 border border-dashed border-outline-gray-3 px-4 py-6 text-center"
					@dragover.prevent
					@drop.prevent="drop"
				>
					<span class="lucide-files size-5 text-ink-gray-5" aria-hidden="true" />
					<span class="text-base text-ink-gray-9">Drop resumes here</span>
					<span class="text-p-sm text-ink-gray-6"
						>PDF or DOCX · up to {{ MAX_RESUME_FILES }} files, 10 MB each</span
					>
					<Button
						icon-left="lucide-upload"
						label="Browse files"
						:disabled="saving || items.length >= MAX_RESUME_FILES"
						@click="fileInput?.click()"
					/>
					<input
						ref="fileInput"
						type="file"
						multiple
						class="hidden"
						:accept="RESUME_TYPES"
						@change="pick"
					/>
				</div>

				<template v-if="items.length">
					<span class="text-sm text-ink-gray-6">{{ summary }}</span>
					<ul
						class="flex flex-col divide-y divide-outline-gray-1 rounded-4 border border-outline-gray-1"
					>
						<li
							v-for="item in items"
							:key="item.id"
							class="flex items-center gap-3 px-3 py-2.5"
						>
							<Spinner
								v-if="item.state === 'reading'"
								class="size-5 text-ink-gray-5"
							/>
							<Avatar
								v-else
								:label="
									item.row
										? `${item.row.first_name} ${item.row.last_name}`
										: item.file.name
								"
								size="md"
							/>
							<span class="flex min-w-0 flex-1 flex-col">
								<span class="truncate text-base text-ink-gray-9">{{
									item.state === "reading" || !item.row
										? item.file.name
										: `${item.row.first_name} ${item.row.last_name}`.trim()
								}}</span>
								<span class="truncate text-sm text-ink-gray-5">
									{{
										item.state === "reading"
											? "Reading the resume…"
											: [
													item.row?.email,
													[
														item.row?.current_title,
														item.row?.current_company,
													]
														.filter(Boolean)
														.join(", "),
													item.note,
											  ]
													.filter(Boolean)
													.join(" · ")
									}}
								</span>
							</span>
							<Badge
								v-if="item.state in BADGES"
								:theme="BADGES[item.state as keyof typeof BADGES].theme"
								:label="BADGES[item.state as keyof typeof BADGES].label"
							/>
							<Button
								variant="ghost"
								icon="lucide-x"
								:aria-label="`Remove ${item.file.name}`"
								:disabled="saving"
								@click="remove(item.id)"
							/>
						</li>
					</ul>
				</template>

				<AddTargetFields
					v-model="target"
					:stages="context.data?.stages ?? []"
					:designation="context.data?.designation ?? null"
					:pick-job="!job"
					:show-owner="false"
				/>
				<Progress
					v-if="saving"
					:value="(done / Math.max(counts.ready, 1)) * 100"
					size="sm"
					:label="`Adding ${done} of ${counts.ready}`"
				/>
			</div>
		</div>

		<template #actions>
			<div class="flex flex-wrap items-center justify-end gap-2">
				<span class="flex-1 text-sm text-ink-gray-5"
					>Duplicates and resumes without an email are skipped</span
				>
				<Button label="Cancel" :disabled="saving" @click="open = false" />
				<Button
					variant="solid"
					:label="`Add ${plural(counts.ready, 'candidate')}`"
					:disabled="
						!counts.ready ||
						counts.reading > 0 ||
						!target.job ||
						context.data?.open === false
					"
					:loading="saving"
					@click="addAll"
				/>
			</div>
		</template>
	</Dialog>
</template>
