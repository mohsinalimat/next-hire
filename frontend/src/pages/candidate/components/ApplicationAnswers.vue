<script setup lang="ts">
import { computed, ref } from "vue";
import { Button } from "frappe-ui";
import { answerBlocks, type Inline } from "../utils/answerText";

const props = defineProps<{ answers: { question: string; answer: string }[] }>();

const LONG_CHARACTERS = 700;

const numbered = computed(() =>
	props.answers.map((row, index) => ({ ...row, number: index + 1 }))
);
const rows = computed(() =>
	numbered.value
		.filter((row) => row.answer.trim())
		.map((row) => ({
			key: row.number,
			number: row.number,
			question: row.question,
			blocks: answerBlocks(row.answer),
			long: row.answer.trim().length > LONG_CHARACTERS,
		}))
);
const unanswered = computed(() =>
	numbered.value
		.filter((row) => !row.answer.trim())
		.map((row) => `${row.number}. ${row.question}`)
);

const expanded = ref<number[]>([]);
function toggle(key: number) {
	expanded.value = expanded.value.includes(key)
		? expanded.value.filter((other) => other !== key)
		: [...expanded.value, key];
}

const LINK_CLASS =
	"break-all text-ink-gray-8 underline decoration-outline-gray-3 underline-offset-2 hover:decoration-ink-gray-5";
const partClass = (part: Inline) =>
	part.href ? LINK_CLASS : part.label ? "font-medium text-ink-gray-8" : "";
</script>

<template>
	<div class="flex flex-col">
		<dl class="flex flex-col divide-y divide-outline-gray-1">
			<div
				v-for="row in rows"
				:key="row.key"
				class="flex flex-col gap-2 py-3 first:pt-0 last:pb-0"
			>
				<dt class="flex gap-2 text-p-sm font-medium text-ink-gray-8">
					<span class="w-6 shrink-0 tabular-nums text-ink-gray-5"
						>{{ row.number }}.</span
					>
					<span class="min-w-0">{{ row.question }}</span>
				</dt>
				<dd
					class="ms-8 min-w-0 border-s-2 border-outline-gray-2 ps-3 text-p-sm text-ink-gray-7"
				>
					<div
						class="relative flex max-w-[72ch] flex-col gap-2"
						:class="
							row.long && !expanded.includes(row.key)
								? 'max-h-60 overflow-hidden'
								: ''
						"
					>
						<template v-for="(block, index) in row.blocks" :key="index">
							<p
								v-if="block.kind === 'heading'"
								class="pt-1 text-p-sm font-medium text-ink-gray-8"
							>
								{{ block.text }}
							</p>
							<p v-else-if="block.kind === 'paragraph'" class="break-words">
								<template v-for="(line, at) in block.lines" :key="at">
									<br v-if="at" />
									<template v-for="(part, n) in line" :key="n">
										<a
											v-if="part.href"
											:href="part.href"
											target="_blank"
											rel="noopener noreferrer"
											:class="partClass(part)"
											>{{ part.text }}</a
										>
										<span v-else :class="partClass(part)">{{
											part.text
										}}</span>
									</template>
								</template>
							</p>
							<component
								:is="block.ordered ? 'ol' : 'ul'"
								v-else
								class="flex flex-col gap-1 ps-5"
								:class="block.ordered ? 'list-decimal' : 'list-disc'"
							>
								<li
									v-for="(item, at) in block.items"
									:key="at"
									class="break-words ps-0.5"
								>
									<template v-for="(part, n) in item" :key="n">
										<a
											v-if="part.href"
											:href="part.href"
											target="_blank"
											rel="noopener noreferrer"
											:class="partClass(part)"
											>{{ part.text }}</a
										>
										<span v-else :class="partClass(part)">{{
											part.text
										}}</span>
									</template>
								</li>
							</component>
						</template>
						<span
							v-if="row.long && !expanded.includes(row.key)"
							class="pointer-events-none absolute inset-x-0 bottom-0 h-12 bg-gradient-to-t from-[var(--nh-card-bg,var(--surface-base))]"
							aria-hidden="true"
						/>
					</div>
					<Button
						v-if="row.long"
						variant="ghost"
						size="sm"
						class="-ms-2 mt-1"
						:icon-right="
							expanded.includes(row.key)
								? 'lucide-chevron-up'
								: 'lucide-chevron-down'
						"
						:label="expanded.includes(row.key) ? 'Show less' : 'Show more'"
						:aria-expanded="expanded.includes(row.key)"
						@click="toggle(row.key)"
					/>
				</dd>
			</div>
		</dl>
		<p
			v-if="unanswered.length"
			class="text-p-sm text-ink-gray-5"
			:class="rows.length ? 'mt-3 border-t border-outline-gray-1 pt-3' : ''"
		>
			<span class="font-medium text-ink-gray-6">Not answered:</span>
			{{ unanswered.join(" · ") }}
		</p>
	</div>
</template>
