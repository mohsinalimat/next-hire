<script setup lang="ts">
import { computed, ref } from "vue";
import { Avatar, Badge, Button, Dropdown, Spinner } from "frappe-ui";
import NextStep from "./NextStep.vue";
import { type Candidate, type Candidates } from "../utils/api";
import { usePagedCall } from "../../../data/paged";
import { DocType } from "../../../constants";
import { deskUrl } from "../../../data/desk";
import { relativeTime } from "../../../data/format";
import { statusTheme } from "../../../data/status";

const props = defineProps<{
	status: string;
	count: number;
	/** The page filters, the same as the list. */
	params: Record<string, unknown>;
	/** True when the user can change a candidate's stage, by dragging or with the Move menu. */
	draggable: boolean;
	/** Every stage, for the Move menu. With a Stage filter, more than the board shows. */
	statuses: string[];
	/** The candidate whose new stage is being saved. Its card dims under a spinner. */
	moving?: string | null;
	/** A move is saving somewhere on the board. */
	saving?: boolean;
}>();
const emit = defineEmits<{ drop: [candidate: Candidate, from: string, to: string] }>();

const CARDS = 10;
const GOOD_RATING = 4;
const DOTS: Record<string, string> = {
	gray: "bg-surface-gray-6",
	blue: "bg-surface-blue-6",
	green: "bg-surface-green-7",
	amber: "bg-surface-amber-6",
	red: "bg-surface-red-7",
	violet: "bg-surface-violet-6",
};

const cardsPerLoad = ref(CARDS);
const candidates = usePagedCall<Candidates>(
	"next_hire.api.candidates.get_candidates",
	() => ({ ...props.params, status: props.status }),
	cardsPerLoad
);
// The board moves cards between columns at once (optimistic), with these.
defineExpose({
	reload: () => candidates.reload(),
	take: (name: string) => candidates.take(name) as Candidate | null,
	put: (row: Candidate) => candidates.put(row),
});

const over = ref(false);

// A move and Show more never overlap. Show more counts its offset from the rows
// on the server, and a move that saves while a page loads shifts those rows, so a
// card would be skipped. Show more waits for every save, and a column that is
// loading more takes no move.
const canMove = computed(() => props.draggable && !candidates.loadingMore);

function onDragStart(event: DragEvent, candidate: Candidate) {
	event.dataTransfer?.setData(
		"application/json",
		JSON.stringify({ candidate, from: props.status })
	);
	if (event.dataTransfer) event.dataTransfer.effectAllowed = "move";
}

function moveOptions(candidate: Candidate) {
	return props.statuses
		.filter((status) => status !== props.status)
		.map((status) => ({
			label: status,
			onClick: () => emit("drop", candidate, props.status, status),
		}));
}

function onDrop(event: DragEvent) {
	over.value = false;
	const data = event.dataTransfer?.getData("application/json");
	if (!data) return;
	const { candidate, from } = JSON.parse(data) as { candidate: Candidate; from: string };
	if (from !== props.status) emit("drop", candidate, from, props.status);
}
</script>

<template>
	<section
		:aria-label="status"
		class="flex max-h-full w-68 shrink-0 flex-col gap-2 rounded-6 p-2 transition-colors"
		:class="over ? 'bg-surface-gray-2' : ''"
		@dragover.prevent="canMove && (over = true)"
		@dragleave="over = false"
		@drop.prevent="canMove && onDrop($event)"
	>
		<div class="flex h-7 items-center gap-2 px-1">
			<span
				class="size-2 shrink-0 rounded-full"
				:class="DOTS[statusTheme(DocType.JOB_APPLICANT, status)]"
			/>
			<span class="grow truncate text-base font-medium text-ink-gray-8">{{ status }}</span>
			<Spinner
				v-if="candidates.refreshing"
				class="size-3.5 text-ink-gray-5"
				aria-label="Updating"
			/>
			<span class="text-xs tabular-nums text-ink-gray-5">{{ count }}</span>
		</div>

		<div
			class="-mx-1 flex min-h-0 flex-col gap-2 overflow-y-auto px-1 pb-1 transition-opacity"
			:class="candidates.refreshing ? 'opacity-50' : ''"
		>
			<template v-if="candidates.pending">
				<div
					v-for="i in 3"
					:key="i"
					class="h-32 rounded-6 bg-surface-gray-2 motion-safe:animate-pulse"
				/>
			</template>
			<p v-else-if="candidates.error" class="px-1 text-sm text-ink-red-7">
				{{ candidates.error.message }}
			</p>
			<p
				v-else-if="!candidates.data?.rows.length"
				class="px-1 py-6 text-center text-sm text-ink-gray-5"
			>
				No candidates
			</p>

			<div
				v-for="row in candidates.data?.rows"
				:key="row.name"
				:draggable="canMove && moving !== row.name"
				class="group/card relative flex shrink-0 flex-col gap-2.5 rounded-6 border border-outline-gray-1 bg-surface-base p-3 shadow-sm hover:border-outline-gray-2"
				:class="canMove ? 'cursor-grab active:cursor-grabbing' : ''"
				:aria-busy="moving === row.name"
				@dragstart="onDragStart($event, row)"
			>
				<a
					:href="deskUrl(DocType.JOB_APPLICANT, row.name)"
					target="_blank"
					rel="noopener"
					class="absolute inset-0 rounded-6"
					:aria-label="row.applicant_name"
					draggable="false"
				/>
				<span
					v-if="moving === row.name"
					class="absolute inset-0 z-10 flex items-center justify-center rounded-6 bg-surface-base/70 text-ink-gray-6"
				>
					<Spinner class="size-4" aria-label="Moving" />
				</span>
				<span class="flex min-w-0 items-center gap-2">
					<Avatar :label="row.applicant_name" size="md" />
					<span class="flex min-w-0 grow flex-col gap-0.5">
						<span class="truncate text-base font-medium text-ink-gray-9">{{
							row.applicant_name
						}}</span>
						<span v-if="row.designation" class="truncate text-xs text-ink-gray-5">{{
							row.designation
						}}</span>
					</span>
					<Badge
						v-if="row.rating"
						:theme="row.rating >= GOOD_RATING ? 'green' : 'gray'"
						:label="`${row.rating}/5`"
						class="tabular-nums"
					/>
				</span>
				<span
					v-if="row.job_title"
					class="inline-flex h-5 max-w-full items-center gap-1.5 self-start overflow-hidden whitespace-nowrap rounded-full bg-surface-gray-2 px-1.5 text-xs text-ink-gray-7"
				>
					<span class="lucide-briefcase size-3 shrink-0" aria-hidden="true" />
					<span class="truncate">{{ row.job_title }}</span>
				</span>
				<span v-if="row.next_step" class="text-sm"
					><NextStep :step="row.next_step"
				/></span>
				<span
					class="flex items-center justify-between gap-2 border-t border-outline-gray-1 pt-2"
				>
					<Avatar
						v-if="row.owner"
						:label="row.owner.full_name"
						:image="row.owner.image ?? undefined"
						size="sm"
						theme="blue"
						:title="`Owner: ${row.owner.full_name}`"
					/>
					<span v-else class="text-xs text-ink-gray-4">Unassigned</span>
					<span class="flex items-center gap-1">
						<span class="text-xs tabular-nums text-ink-gray-5" title="Last activity">
							{{ relativeTime(row.last_activity) }}
						</span>
						<span
							v-if="canMove && moving !== row.name && statuses.length > 1"
							class="relative z-10 opacity-0 transition-opacity group-focus-within/card:opacity-100 group-hover/card:opacity-100"
						>
							<Dropdown :options="moveOptions(row)" align="end">
								<Button
									variant="ghost"
									size="sm"
									icon="lucide-arrow-right-left"
									:aria-label="`Move ${row.applicant_name} to another stage`"
									title="Move to"
								/>
							</Dropdown>
						</span>
					</span>
				</span>
			</div>

			<Button
				v-if="candidates.data && candidates.data.rows.length < candidates.data.total"
				variant="ghost"
				:loading="candidates.loadingMore"
				:disabled="candidates.busy || saving"
				:label="`Show ${Math.min(
					CARDS,
					candidates.data.total - candidates.data.rows.length
				)} more`"
				@click="candidates.loadMore"
			/>
		</div>
	</section>
</template>
