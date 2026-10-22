<script setup lang="ts">
import { ref } from "vue";
import { Avatar, Badge, Button } from "frappe-ui";
import { relativeTime } from "../../../data/format";
import { RESULT_THEMES, type Feedback } from "../utils/api";

const props = withDefaults(
	defineProps<{
		feedback: Feedback;
		/** The interview, shown under the reviewer's name. */
		interview?: string | null;
		open?: boolean;
	}>(),
	{ interview: null, open: true }
);

const expanded = ref(props.open);
</script>

<template>
	<article class="flex flex-col gap-3 rounded-4 border border-outline-gray-1 px-3 py-2.5">
		<div class="flex items-center gap-3">
			<Avatar
				:label="feedback.interviewer.full_name"
				:image="feedback.interviewer.image ?? undefined"
				size="md"
			/>
			<span class="flex min-w-0 flex-1 flex-col">
				<span class="truncate text-base text-ink-gray-9">{{
					feedback.interviewer.full_name
				}}</span>
				<span class="truncate text-sm text-ink-gray-5">
					{{ interview ? `${interview} · ` : "" }}Submitted
					{{ relativeTime(feedback.submitted_on) }}
				</span>
			</span>
			<Badge
				v-if="feedback.result"
				:theme="RESULT_THEMES[feedback.result] ?? 'gray'"
				:label="feedback.result"
			/>
			<span v-if="feedback.rating" class="text-lg font-medium tabular-nums text-ink-gray-9">
				{{ feedback.rating }}<span class="text-sm text-ink-gray-5"> / 5</span>
			</span>
			<Button
				variant="ghost"
				:icon="expanded ? 'lucide-chevron-up' : 'lucide-chevron-down'"
				:aria-label="expanded ? 'Hide the feedback' : 'Show the feedback'"
				:aria-expanded="expanded"
				@click="expanded = !expanded"
			/>
		</div>
		<div v-if="expanded" class="flex flex-col gap-3 pl-11">
			<div
				v-if="feedback.skills.length"
				class="grid grid-cols-[repeat(auto-fill,minmax(7.5rem,1fr))] gap-2"
			>
				<div
					v-for="skill in feedback.skills"
					:key="skill.skill"
					class="flex flex-col gap-0.5 rounded-4 bg-surface-gray-1 px-2.5 py-2"
				>
					<span class="truncate text-xs text-ink-gray-5" :title="skill.skill">{{
						skill.skill
					}}</span>
					<span class="text-lg font-medium tabular-nums text-ink-gray-9">
						{{ skill.rating ?? "—" }}
					</span>
				</div>
			</div>
			<p
				v-if="feedback.comment"
				class="whitespace-pre-line border-l-2 border-outline-gray-2 pl-3 text-p-base text-ink-gray-7"
			>
				{{ feedback.comment }}
			</p>
			<p v-else-if="!feedback.skills.length" class="text-sm text-ink-gray-5">No comment.</p>
		</div>
	</article>
</template>
