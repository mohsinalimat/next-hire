<script setup lang="ts">
import { computed, reactive } from "vue";
import { Button, Progress, TabButtons, Textarea } from "frappe-ui";
import type { Verdict } from "../../../../constants";
import {
	VERDICT_OPTIONS,
	answerComplete,
	noteRequired,
	type Answer,
	type EvaluationForm,
} from "../../utils/evaluation";

/**
 * Step 4: the form as panelists fill it. One section per skill, then Overall with the
 * recommendation and the comments. The parent owns the answers and the open section.
 */
const props = defineProps<{
	form: EvaluationForm;
	applicantName: string;
	jobTitle: string | null;
}>();
const answers = defineModel<Answer[]>("answers", { required: true });
const recommendation = defineModel<Verdict | null>("recommendation", { required: true });
const comment = defineModel<string>("comment", { required: true });
/** The open section: a skill's index, or the skills' count for Overall. */
const section = defineModel<number>("section", { required: true });

const overallIndex = computed(() => props.form.skills.length);
const isOverall = computed(() => section.value >= overallIndex.value);
const current = computed(() => props.form.skills[section.value] ?? null);

function complete(answer: Answer): boolean {
	return answerComplete(answer, props.form.note_on_no);
}
function needsNote(answer: Answer): boolean {
	return noteRequired(answer, props.form.note_on_no);
}
function itemsOf(skill: string) {
	return answers.value.filter((row) => row.skill === skill);
}

const nav = computed(() => [
	...props.form.skills.map((row) => {
		const items = itemsOf(row.skill);
		const done = items.filter(complete).length;
		return { name: row.skill, done, total: items.length };
	}),
	{ name: "Overall", done: recommendation.value ? 1 : 0, total: 1 },
]);
const rated = computed(() => nav.value.reduce((sum, row) => sum + row.done, 0));
const total = computed(() => nav.value.reduce((sum, row) => sum + row.total, 0));

// Notes opened by hand, by answer index. A note a verdict asks for is always open.
const openNotes = reactive(new Set<number>());
function indexOf(answer: Answer) {
	return answers.value.indexOf(answer);
}
function noteShown(answer: Answer): boolean {
	return openNotes.has(indexOf(answer)) || Boolean(answer.note) || needsNote(answer);
}
function toggleNote(answer: Answer) {
	const index = indexOf(answer);
	if (openNotes.has(index)) openNotes.delete(index);
	else openNotes.add(index);
}

function update(answer: Answer, change: Partial<Answer>) {
	const index = indexOf(answer);
	answers.value = answers.value.map((row, at) => (at === index ? { ...row, ...change } : row));
}
</script>

<template>
	<div class="grid grid-cols-1 gap-5 sm:grid-cols-[13rem_1fr]">
		<nav class="flex flex-col gap-1 sm:sticky sm:top-0 sm:self-start" aria-label="Sections">
			<span class="px-2 pb-1 text-xs text-ink-gray-5">Sections</span>
			<Button
				v-for="(row, index) in nav"
				:key="row.name"
				variant="ghost"
				class="!justify-start"
				:class="{ '!bg-surface-gray-2': index === section }"
				:aria-current="index === section ? 'true' : undefined"
				@click="section = index"
			>
				<span class="flex w-full min-w-0 items-center gap-2">
					<span class="flex-1 truncate text-left">{{ row.name }}</span>
					<span
						v-if="row.done === row.total"
						class="lucide-check size-3.5 text-ink-green-6"
						aria-label="Done"
					/>
					<span v-else class="text-xs tabular-nums text-ink-gray-5"
						>{{ row.done }}/{{ row.total }}</span
					>
				</span>
			</Button>
			<div class="mt-3 flex flex-col gap-1.5 px-2">
				<Progress :value="total ? (rated / total) * 100 : 0" size="sm" />
				<span class="text-xs text-ink-gray-5">{{ rated }} of {{ total }} rated</span>
			</div>
		</nav>

		<section v-if="!isOverall && current" class="flex min-w-0 flex-col gap-4">
			<div class="flex flex-col gap-0.5">
				<div class="flex items-baseline justify-between gap-2">
					<span class="text-lg font-medium text-ink-gray-9">{{ current.skill }}</span>
					<span class="text-sm text-ink-gray-5"
						>{{ nav[section].done }} of {{ nav[section].total }} rated</span
					>
				</div>
				<span v-if="current.description" class="text-p-sm text-ink-gray-6">{{
					current.description
				}}</span>
			</div>

			<div
				v-for="(answer, index) in itemsOf(current.skill)"
				:key="answer.question ?? answer.skill"
				class="flex flex-col gap-2.5 rounded-4 border border-outline-gray-1 p-3"
			>
				<div class="flex items-start gap-2">
					<span class="flex-1 text-p-base text-ink-gray-9">
						<span class="me-1.5 text-sm tabular-nums text-ink-gray-5"
							>Q{{ index + 1 }}</span
						>
						{{
							answer.question ?? `How strong is ${applicantName} in ${answer.skill}?`
						}}
					</span>
					<Button
						v-if="!needsNote(answer)"
						variant="ghost"
						icon-left="lucide-message-square"
						:label="noteShown(answer) ? 'Hide note' : 'Add note'"
						:aria-expanded="noteShown(answer)"
						@click="toggleNote(answer)"
					/>
					<span v-else class="text-xs text-ink-gray-5">Note required</span>
				</div>
				<TabButtons
					:model-value="answer.verdict ?? undefined"
					:options="VERDICT_OPTIONS"
					:aria-label="answer.question ?? answer.skill"
					@update:model-value="(value) => update(answer, { verdict: value as Verdict })"
				/>
				<Textarea
					v-if="noteShown(answer)"
					:model-value="answer.note"
					:rows="2"
					:placeholder="
						needsNote(answer)
							? 'Why this answer? Required for No and Strong no'
							: 'Add a note'
					"
					aria-label="Note"
					@update:model-value="(value: string) => update(answer, { note: value })"
				/>
			</div>
		</section>

		<section v-else class="flex min-w-0 flex-col gap-4">
			<span class="text-lg font-medium text-ink-gray-9">Overall</span>
			<div class="flex flex-col gap-2">
				<span class="text-p-base text-ink-gray-9">
					Would you hire {{ applicantName }}{{ jobTitle ? ` as ${jobTitle}` : "" }}?
				</span>
				<TabButtons
					:model-value="recommendation ?? undefined"
					:options="VERDICT_OPTIONS"
					aria-label="Overall recommendation"
					@update:model-value="(value) => (recommendation = value as Verdict)"
				/>
			</div>
			<div class="flex flex-col gap-1.5">
				<label for="evaluation-comment" class="text-sm text-ink-gray-7">Comments</label>
				<Textarea
					id="evaluation-comment"
					v-model="comment"
					:rows="5"
					placeholder="Explain why you gave this recommendation"
				/>
			</div>
		</section>
	</div>
</template>
