<script setup lang="ts">
import { computed } from "vue";
import { Badge, Button } from "frappe-ui";
import { VERDICTS } from "../../constants";
import { formItems, panelMinutes, countLabel, type FormSkill } from "../../data/evaluationForm";

/** Step 3 of the form editor: the whole form, before the preview. */
const skills = defineModel<FormSkill[]>({ required: true });
const emit = defineEmits<{ edit: [skill: string] }>();

const questions = computed(() => skills.value.reduce((sum, row) => sum + row.questions.length, 0));
const time = computed(() => panelMinutes(formItems({ skills: skills.value }).length + 1));

function remove(skill: string, question: string) {
	skills.value = skills.value.map((row) =>
		row.skill === skill
			? { ...row, questions: row.questions.filter((item) => item.question !== question) }
			: row
	);
}
</script>

<template>
	<div class="flex flex-col gap-4">
		<dl
			class="grid grid-cols-3 divide-x divide-outline-gray-2 rounded-4 border border-outline-gray-3"
		>
			<div class="flex flex-col gap-0.5 px-4 py-3">
				<dt class="text-sm text-ink-gray-6">Skills</dt>
				<dd class="text-xl font-semibold tabular-nums text-ink-gray-9">
					{{ skills.length }}
				</dd>
			</div>
			<div class="flex flex-col gap-0.5 px-4 py-3">
				<dt class="text-sm text-ink-gray-6">Questions</dt>
				<dd class="text-xl font-semibold tabular-nums text-ink-gray-9">{{ questions }}</dd>
			</div>
			<div class="flex flex-col gap-0.5 px-4 py-3">
				<dt class="text-sm text-ink-gray-6">Time for panelists</dt>
				<dd class="text-xl font-semibold text-ink-gray-9">{{ time }}</dd>
			</div>
		</dl>

		<section
			v-for="row in skills"
			:key="row.skill"
			class="flex flex-col gap-2 rounded-4 border border-outline-gray-2 p-3"
		>
			<div class="flex items-center gap-2">
				<span class="text-base font-medium text-ink-gray-9">{{ row.skill }}</span>
				<span class="text-sm text-ink-gray-5">{{ countLabel(row.questions.length) }}</span>
				<Button
					class="ms-auto"
					variant="ghost"
					icon-left="lucide-pencil"
					:aria-label="`Edit ${row.skill}`"
					@click="emit('edit', row.skill)"
				>
					Edit
				</Button>
			</div>
			<p
				v-if="!row.questions.length"
				class="flex items-center gap-2 rounded-4 bg-surface-amber-1 px-3 py-2 text-p-sm text-ink-amber-8"
			>
				<span class="lucide-circle-alert size-4 shrink-0" aria-hidden="true" />
				No questions yet. Panelists rate {{ row.skill }} as a whole.
			</p>
			<ol v-else class="flex flex-col divide-y divide-outline-gray-1">
				<li
					v-for="(item, index) in row.questions"
					:key="item.question"
					class="flex items-start gap-3 py-2"
				>
					<span class="w-7 shrink-0 text-sm tabular-nums text-ink-gray-5"
						>Q{{ index + 1 }}</span
					>
					<span class="flex min-w-0 flex-1 flex-col gap-1.5">
						<span class="text-p-base text-ink-gray-9">{{ item.question }}</span>
						<span class="flex flex-wrap gap-1" aria-hidden="true">
							<Badge v-for="verdict in VERDICTS" :key="verdict" :label="verdict" />
						</span>
					</span>
					<Button
						variant="ghost"
						icon="lucide-x"
						:aria-label="`Remove ${item.question}`"
						@click="remove(row.skill, item.question)"
					/>
				</li>
			</ol>
		</section>

		<p class="text-p-sm text-ink-gray-6">
			<template v-if="questions">
				Panelists rate only the questions they asked, at least one, and always add an
				overall recommendation with a comment.
			</template>
			<template v-else>
				Panelists rate each skill as a whole and always add an overall recommendation with
				a comment.
			</template>
		</p>
	</div>
</template>
