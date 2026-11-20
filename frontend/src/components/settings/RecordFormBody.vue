<script setup lang="ts">
import RecordField from "./RecordField.vue";
import SettingsSection from "./SettingsSection.vue";
import { WIDE_TYPES, type RecordField as Field, type RecordValues } from "../../data/records";

defineProps<{
	groups: { label: string | null; fields: Field[] }[];
	values: RecordValues;
	required: (field: Field) => boolean;
	locked: (field: Field) => boolean;
}>();
/**
 * The fields of a group that take the whole row: the wide ones (text areas, editors,
 * tables), and a field that would sit alone in its row, because the next one is wide
 * or there is none.
 */
function fullWidth(fields: Field[]): Set<string> {
	const full = new Set<string>();
	let column = 0;
	fields.forEach((field, index) => {
		const wide = WIDE_TYPES.includes(field.fieldtype);
		const next = fields[index + 1];
		if (wide || (column === 0 && (!next || WIDE_TYPES.includes(next.fieldtype)))) {
			full.add(field.fieldname!);
			column = 0;
		} else {
			column = column === 0 ? 1 : 0;
		}
	});
	return full;
}

const emit = defineEmits<{
	edited: [fieldname: string];
	set: [fieldname: string, value: unknown];
}>();
</script>

<template>
	<SettingsSection
		v-for="(group, index) in groups"
		:key="index"
		:title="group.label ?? (index === 0 ? 'Details' : '')"
	>
		<div class="grid grid-cols-1 gap-x-4 gap-y-3 sm:grid-cols-2">
			<div
				v-for="field in group.fields"
				:key="field.fieldname"
				:class="fullWidth(group.fields).has(field.fieldname!) ? 'sm:col-span-2' : ''"
			>
				<RecordField
					:model-value="values[field.fieldname!]"
					:field="field"
					:required="required(field)"
					:disabled="locked(field)"
					@update:model-value="(value: unknown) => emit('set', field.fieldname!, value)"
					@edited="emit('edited', field.fieldname!)"
				/>
			</div>
		</div>
	</SettingsSection>
</template>
