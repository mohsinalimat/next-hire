<script setup lang="ts">
import { computed } from "vue";
import { Button, Combobox } from "frappe-ui";
import type { SendableField } from "../../data/scoring";

const props = withDefaults(
	defineProps<{ options: SendableField[]; disabled?: boolean; label: string }>(),
	{ disabled: false }
);
const fields = defineModel<string[]>({ required: true });

const byName = computed(() => new Map(props.options.map((field) => [field.fieldname, field])));
const available = computed(() =>
	props.options
		.filter((field) => !fields.value.includes(field.fieldname))
		.map((field) => ({
			label: field.label,
			value: field.fieldname,
			description: `${field.fieldname} · ${field.fieldtype}${
				field.hidden ? " · hidden" : ""
			}`,
		}))
);

function add(fieldname: unknown) {
	if (typeof fieldname === "string" && fieldname && !fields.value.includes(fieldname)) {
		fields.value = [...fields.value, fieldname];
	}
}
function remove(fieldname: string) {
	fields.value = fields.value.filter((item) => item !== fieldname);
}
</script>

<template>
	<div class="flex min-w-0 flex-col gap-2">
		<div v-if="fields.length" class="flex flex-wrap gap-1.5" :aria-label="label">
			<span
				v-for="fieldname in fields"
				:key="fieldname"
				class="flex max-w-full items-center gap-1 rounded-full bg-surface-gray-2 py-0.5 pe-1 ps-2.5 text-sm text-ink-gray-8"
				:title="`${fieldname} · ${byName.get(fieldname)?.fieldtype ?? ''}`"
			>
				<span class="truncate">{{ byName.get(fieldname)?.label ?? fieldname }}</span>
				<Button
					v-if="!props.disabled"
					variant="ghost"
					size="sm"
					icon="lucide-x"
					class="!size-5"
					:aria-label="`Stop sending ${byName.get(fieldname)?.label ?? fieldname}`"
					@click="remove(fieldname)"
				/>
			</span>
		</div>
		<span v-else class="text-sm text-ink-gray-5">No fields: nothing is sent.</span>
		<Combobox
			v-if="!props.disabled"
			:model-value="null"
			:options="available"
			placeholder="Search fields"
			empty-text="No other field can be sent"
			@update:model-value="add"
		>
			<template #trigger>
				<Button
					class="self-start"
					variant="subtle"
					icon-left="lucide-plus"
					label="Add a field"
				/>
			</template>
		</Combobox>
	</div>
</template>
