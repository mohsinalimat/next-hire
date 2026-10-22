<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Avatar, Combobox } from "frappe-ui";
import { LinkDocType } from "../constants";
import { useCachedCall } from "../data/call";
import { useDebounced } from "../data/debounce";
import type { Person } from "../data/people";

const props = withDefaults(
	defineProps<{
		doctype: string;
		placeholder?: string;
		disabled?: boolean;
		/** What to show for the current value before the search has loaded it, such as a full name. */
		valueLabel?: string | null;
		/** The image of the current user value, for its avatar. */
		valueImage?: string | null;
		/** Hide the "None" option, for a required field. */
		required?: boolean;
		/** For users: list only the users who have this role. */
		userRole?: string | null;
		/**
		 * Desk filters for the search, as a JSON string (a string, so a new object on
		 * each render does not send the search again): `[["company", "=", "X"]]`.
		 */
		filters?: string | null;
		/** Records the menu loads at first and per search. Filters use 5. */
		limit?: number;
	}>(),
	{
		placeholder: "None",
		disabled: false,
		valueLabel: null,
		valueImage: null,
		required: false,
		userRole: null,
		filters: null,
		limit: 10,
	}
);

const value = defineModel<string | null>({ required: true });

type LinkResult = { value: string; label?: string; description?: string };
type Option = { label: string; value: string; description?: string; image?: string | null };

// Combobox values cannot be empty, so the empty choice (labelled with the placeholder) uses this one.
const NONE = "__none__";

const isUser = computed(() => props.doctype === LinkDocType.USER);

const query = ref("");
const search = useDebounced(() => query.value);

// A form can have many link fields, so each one loads only once its menu is opened.
const opened = ref(false);
const links = useCachedCall<LinkResult[]>(
	"frappe.desk.search.search_link",
	() => ({
		doctype: props.doctype,
		txt: search.value,
		page_length: props.limit,
		filters: props.filters || undefined,
	}),
	() => opened.value && !isUser.value
);
const users = useCachedCall<Person[]>(
	"next_hire.api.people.search_users",
	() => ({ txt: search.value, limit: props.limit, role: props.userRole || undefined }),
	() => opened.value && isUser.value
);
const results = computed(() => (isUser.value ? users : links));

function onOpen(open: boolean) {
	if (!open) return;
	opened.value = true;
	query.value = "";
}

function fromLink(row: LinkResult): Option {
	const title = row.label && row.label !== row.value ? row.label : row.description || row.value;
	return {
		label: title,
		value: row.value,
		description: title !== row.value ? row.value : undefined,
	};
}

function fromUser(row: Person): Option {
	return {
		label: row.full_name,
		value: row.user,
		description: row.full_name !== row.user ? row.user : undefined,
		image: row.image,
	};
}

const rows = computed<Option[]>(() =>
	isUser.value ? (users.data ?? []).map(fromUser) : (links.data ?? []).map(fromLink)
);

// Every option seen, by value. The menu shows the selected value's label from its
// options, so a value picked from a search keeps its label once the search clears.
const seen = new Map<string, Option>();
watch(rows, (next) => next.forEach((row) => seen.set(row.value, row)), { immediate: true });

const current = computed<Option | null>(() => {
	if (!value.value) return null;
	return (
		seen.get(value.value) ?? {
			label: props.valueLabel || value.value,
			value: value.value,
			image: isUser.value ? props.valueImage : undefined,
		}
	);
});

const options = computed(() => {
	const list = [...rows.value];
	const selectedRow = current.value;
	if (selectedRow && !list.some((row) => row.value === selectedRow.value)) {
		// The current value is always an option. During a search it goes last.
		if (search.value) list.push(selectedRow);
		else list.unshift(selectedRow);
	}
	const none = search.value || props.required ? [] : [{ label: props.placeholder, value: NONE }];
	return [...none, ...list];
});

const selected = computed({
	get: () => value.value || NONE,
	set: (next: string | number | null | undefined) =>
		(value.value = !next || next === NONE ? null : String(next)),
});
</script>

<template>
	<Combobox
		v-model="selected"
		v-model:query="query"
		:options="options"
		:filterable="false"
		:loading="results.pending || (results.fetching && Boolean(search))"
		:disabled="disabled"
		trigger="button"
		class="w-full min-w-0"
		:placeholder="placeholder"
		:empty-text="`No ${doctype} matches`"
		@update:open="onOpen"
	>
		<template v-if="isUser" #item-prefix="{ item }">
			<Avatar
				v-if="item.value !== NONE"
				size="sm"
				shape="circle"
				:image="item.image"
				:label="item.label"
			/>
		</template>
	</Combobox>
</template>
