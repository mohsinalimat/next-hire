<script setup lang="ts">
import { computed, h, ref } from "vue";
import { MultiSelect } from "frappe-ui";
import UserAvatar from "./UserAvatar.vue";
import { LinkDocType } from "../constants";
import { useCachedCall } from "../data/call";
import { useDebounced } from "../data/debounce";

const props = withDefaults(
	defineProps<{ doctype: string; placeholder?: string; limit?: number }>(),
	{ placeholder: "Pick values", limit: 5 }
);
const value = defineModel<string[]>({ required: true });

type LinkResult = { value: string; label?: string; description?: string };
type EmployeeResult = {
	employee: string;
	full_name: string;
	image: string | null;
	designation: string | null;
};

const query = ref("");
const search = useDebounced(() => query.value);

// Employees are people: a search by name with photo and designation (`search_employees`),
// as LinkCombobox does.
const isEmployee = computed(() => props.doctype === LinkDocType.EMPLOYEE);
const opened = ref(false);
const links = useCachedCall<LinkResult[]>(
	"frappe.desk.search.search_link",
	() => ({ doctype: props.doctype, txt: search.value, page_length: props.limit }),
	() => opened.value && !isEmployee.value
);
const employees = useCachedCall<EmployeeResult[]>(
	"next_hire.api.people.search_employees",
	() => ({ txt: search.value, limit: props.limit }),
	() => opened.value && isEmployee.value
);
const loading = computed(() => {
	const source = isEmployee.value ? employees : links;
	return source.pending || (source.fetching && Boolean(search.value));
});

// Every label and image seen, by value, so a picked record keeps them after the search changes.
const labels = new Map<string, string>();
const images = new Map<string, string | null>();
function avatar(value: string, label: string) {
	return () => h(UserAvatar, { label, image: images.get(value) ?? undefined, size: "sm" });
}
const options = computed(() => {
	const rows = isEmployee.value
		? (employees.data ?? []).map((row) => {
				labels.set(row.employee, row.full_name);
				images.set(row.employee, row.image);
				return {
					label: row.full_name,
					value: row.employee,
					description: [row.designation, row.employee].filter(Boolean).join(" · "),
					slots: { prefix: avatar(row.employee, row.full_name) },
				};
		  })
		: (links.data ?? []).map((row) => {
				const label = row.label && row.label !== row.value ? row.label : row.value;
				labels.set(row.value, label);
				return {
					label,
					value: row.value,
					description: label !== row.value ? row.value : undefined,
				};
		  });
	const missing = value.value
		.filter((name) => !rows.some((row) => row.value === name))
		.map((name) => ({
			label: labels.get(name) ?? name,
			value: name,
			...(isEmployee.value
				? { slots: { prefix: avatar(name, labels.get(name) ?? name) } }
				: {}),
		}));
	return [...missing, ...rows];
});

const model = computed({
	get: () => value.value,
	set: (next: Array<string | number>) => (value.value = next.map(String)),
});
</script>

<template>
	<MultiSelect
		v-model="model"
		v-model:query="query"
		:options="options"
		:filterable="false"
		:loading="loading"
		:placeholder="placeholder"
		:empty-text="`No ${doctype} matches`"
		class="w-full min-w-0"
		@update:open="(open: boolean) => open && (opened = true)"
	/>
</template>
