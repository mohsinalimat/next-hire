<script setup lang="ts">
import { ref, watch } from "vue";
import { Button } from "frappe-ui";
import LinkCombobox from "../LinkCombobox.vue";
import { DocType } from "../../constants";

const props = withDefaults(defineProps<{ disabled?: boolean }>(), { disabled: false });
const skills = defineModel<string[]>({ required: true });

const picked = ref<string | null>(null);
watch(picked, (skill) => {
	if (!skill) return;
	if (!skills.value.includes(skill)) skills.value = [...skills.value, skill];
	picked.value = null;
});
function remove(skill: string) {
	skills.value = skills.value.filter((item) => item !== skill);
}
</script>

<template>
	<div class="flex min-w-0 flex-col gap-2">
		<div v-if="skills.length" class="flex flex-wrap gap-1.5">
			<span
				v-for="skill in skills"
				:key="skill"
				class="flex max-w-full items-center gap-1 rounded-full bg-surface-gray-2 py-0.5 pe-1 ps-2.5 text-sm text-ink-gray-8"
			>
				<span class="truncate">{{ skill }}</span>
				<Button
					v-if="!props.disabled"
					variant="ghost"
					size="sm"
					icon="lucide-x"
					class="!size-5"
					:aria-label="`Remove ${skill}`"
					@click="remove(skill)"
				/>
			</span>
		</div>
		<LinkCombobox
			v-if="!props.disabled"
			v-model="picked"
			:actions="false"
			:doctype="DocType.SKILL"
			placeholder="Add a skill"
		/>
		<span v-else-if="!skills.length" class="text-sm text-ink-gray-4">No skills</span>
	</div>
</template>
