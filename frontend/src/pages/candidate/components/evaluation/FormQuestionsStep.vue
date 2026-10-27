<script setup lang="ts">
import { computed, ref } from "vue";
import { Button, Checkbox, TextInput } from "frappe-ui";
import { useCachedCall } from "../../../../data/call";
import { plural } from "../../../../data/format";
import { EVALUATION_API, type FormSkill, type LibraryQuestion } from "../../utils/evaluation";

/** Step 2 of the form editor: the questions of each picked skill. */
const props = defineProps<{ canAdd: boolean }>();
const skills = defineModel<FormSkill[]>({ required: true });
/** The skill shown on the right. */
const current = defineModel<string | null>("skill", { required: true });

const section = computed(
	() => skills.value.find((row) => row.skill === current.value) ?? skills.value[0] ?? null
);
const library = useCachedCall<LibraryQuestion[]>(
	EVALUATION_API + "get_questions",
	() => ({ skill: section.value?.skill }),
	() => Boolean(section.value)
);

const picked = computed(() => new Set(section.value?.questions.map((row) => row.question)));
// The skill's picked questions first (those not in the library list too), then the library.
const rows = computed(() => {
	const listed = library.data ?? [];
	const known = new Set(listed.map((row) => row.question));
	const own = (section.value?.questions ?? [])
		.filter((row) => !known.has(row.question))
		.map((row) => ({ question: row.question, used_in: null as number | null }));
	return [...own, ...listed];
});
const empty = computed(() => skills.value.filter((row) => !row.questions.length));

function setQuestions(skill: string, questions: { question: string }[]) {
	skills.value = skills.value.map((row) => (row.skill === skill ? { ...row, questions } : row));
}

function toggle(question: string, on: boolean) {
	const target = section.value;
	if (!target) return;
	setQuestions(
		target.skill,
		on
			? [...target.questions, { question }]
			: target.questions.filter((row) => row.question !== question)
	);
}

const draft = ref("");
function addOwn() {
	const text = draft.value.trim();
	if (!text || !section.value || picked.value.has(text)) {
		draft.value = "";
		return;
	}
	toggle(text, true);
	draft.value = "";
}

function usedLabel(used: number | null): string {
	if (used === null) return "Your question · added to this form";
	return used ? `Used in ${plural(used, "interview type")}` : "Not used yet";
}
</script>

<template>
	<div class="grid grid-cols-1 gap-5 sm:grid-cols-[13rem_1fr]">
		<nav
			class="flex flex-col gap-1 sm:sticky sm:top-0 sm:self-start"
			aria-label="Skills you picked"
		>
			<span class="px-2 pb-1 text-xs text-ink-gray-5">Skills you picked</span>
			<Button
				v-for="row in skills"
				:key="row.skill"
				variant="ghost"
				class="!justify-start"
				:class="{ '!bg-surface-gray-2': row.skill === section?.skill }"
				:aria-current="row.skill === section?.skill ? 'true' : undefined"
				@click="current = row.skill"
			>
				<span class="flex w-full min-w-0 items-center gap-2">
					<span class="flex-1 truncate text-left">{{ row.skill }}</span>
					<span
						v-if="row.questions.length"
						class="text-xs tabular-nums text-ink-gray-5"
						>{{ row.questions.length }}</span
					>
					<span
						v-else
						class="lucide-circle-alert size-3.5 text-ink-amber-7"
						aria-label="No questions yet"
					/>
				</span>
			</Button>
			<p v-if="empty.length" class="px-2 pt-2 text-p-xs text-ink-amber-8">
				{{ empty.map((row) => row.skill).join(", ") }}
				{{ empty.length === 1 ? "has" : "have" }} no questions yet. Panelists rate
				{{ empty.length === 1 ? "it" : "them" }} as a whole.
			</p>
		</nav>

		<section v-if="section" class="flex min-w-0 flex-col gap-3">
			<div class="flex items-baseline justify-between gap-2">
				<span class="text-base font-medium text-ink-gray-9"
					>{{ section.skill }} questions</span
				>
				<span class="text-sm text-ink-gray-5"
					>{{ section.questions.length }} selected · pick 1–3</span
				>
			</div>
			<span class="text-xs text-ink-gray-5"
				>From the question library, the most used first</span
			>

			<div v-if="library.pending" class="flex flex-col gap-2">
				<div
					v-for="i in 4"
					:key="i"
					class="h-12 rounded-4 bg-surface-gray-2 motion-safe:animate-pulse"
				/>
			</div>
			<ul
				v-else-if="rows.length"
				class="flex flex-col gap-1.5"
				:class="{ 'opacity-60': library.refreshing }"
			>
				<li v-for="row in rows" :key="row.question">
					<label
						class="flex cursor-pointer items-start gap-3 rounded-4 border px-3 py-2.5 transition-colors"
						:class="
							picked.has(row.question)
								? 'border-outline-gray-4 bg-surface-gray-1'
								: 'border-outline-gray-1 hover:border-outline-gray-2'
						"
					>
						<Checkbox
							:model-value="picked.has(row.question)"
							class="mt-0.5"
							@update:model-value="(on) => toggle(row.question, Boolean(on))"
						/>
						<span class="flex min-w-0 flex-col gap-0.5">
							<span class="text-p-base text-ink-gray-9">{{ row.question }}</span>
							<span class="text-xs text-ink-gray-5">{{
								usedLabel(row.used_in)
							}}</span>
						</span>
					</label>
				</li>
			</ul>
			<p v-else class="rounded-4 bg-surface-gray-1 px-3 py-4 text-p-sm text-ink-gray-6">
				The library has no {{ section.skill }} questions yet.{{
					props.canAdd ? " Write the first one below." : ""
				}}
			</p>

			<form v-if="props.canAdd" class="flex gap-2" @submit.prevent="addOwn">
				<TextInput
					v-model="draft"
					class="flex-1"
					:placeholder="`Write your own ${section.skill} question`"
					:aria-label="`Write your own ${section.skill} question`"
				/>
				<Button
					type="submit"
					icon-left="lucide-plus"
					label="Add"
					:disabled="!draft.trim()"
				/>
			</form>
			<span v-if="props.canAdd" class="text-xs text-ink-gray-5"
				>New questions are added to the question library when you save the form.</span
			>
		</section>
	</div>
</template>
