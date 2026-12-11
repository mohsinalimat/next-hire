<script setup lang="ts">
import { computed, ref, useAttrs, watch } from "vue";
import { Button, Combobox } from "frappe-ui";
import UserAvatar from "./UserAvatar.vue";
import { LinkDocType } from "../constants";
import { useCachedCall } from "../data/call";
import { useDebounced } from "../data/debounce";
import type { Person } from "../data/people";
import { appRoute, creatableInApp, createLabel } from "../data/links";
import { openRecord } from "../data/recordDialog";

defineOptions({ inheritAttrs: false });
const attrs = useAttrs();
const fieldAttrs = computed(() =>
	Object.fromEntries(Object.entries(attrs).filter(([key]) => key !== "class" && key !== "style"))
);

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
		/** For users: holders of an HRMS hiring role first, each with their designation (interviewer pickers). */
		hiringFirst?: boolean;
		/**
		 * Desk filters for the search, as a JSON string (a string, so a new object on
		 * each render does not send the search again): `[["company", "=", "X"]]`.
		 */
		filters?: string | null;
		/** Records the menu loads at first and per search. Filters use 5. */
		limit?: number;
		/** Text at the end of an option and of the chosen value, such as a match score. */
		itemSuffix?: ((value: string) => string | undefined) | null;
		/**
		 * As Frappe's link field: a button that opens the chosen record in Next Hire, and
		 * "Create a new …" for a Setup doctype the user may create. Off in toolbars.
		 */
		actions?: boolean;
	}>(),
	{
		placeholder: "None",
		disabled: false,
		valueLabel: null,
		valueImage: null,
		required: false,
		userRole: null,
		hiringFirst: false,
		filters: null,
		limit: 10,
		itemSuffix: null,
		actions: true,
	}
);
/** `loaded`: the values of the options the menu shows, for `itemSuffix` to look up. */
const emit = defineEmits<{ loaded: [values: string[]] }>();

const value = defineModel<string | null>({ required: true });

type LinkResult = { value: string; label?: string; description?: string };
type Option = { label: string; value: string; description?: string; image?: string | null };

// Combobox values cannot be empty, so the empty choice (labelled with the placeholder) uses this one.
const NONE = "__none__";
// The "Create a new …" choice, which opens the record dialog instead of picking.
const CREATE = "__create__";

// The chosen record's page in Next Hire, and whether a new one can be made here.
const openRoute = computed(() =>
	props.actions && value.value ? appRoute(props.doctype, value.value) : null
);
const creatable = computed(() =>
	props.actions && !props.disabled ? creatableInApp(props.doctype) : null
);
function create() {
	if (!creatable.value) return;
	openRecord(creatable.value, null, (name) => {
		if (name) value.value = name;
	});
}

const isUser = computed(() => props.doctype === LinkDocType.USER);
// Employees are people too: a search by name with photo and designation (`search_employees`).
const isEmployee = computed(() => props.doctype === LinkDocType.EMPLOYEE);
const isPerson = computed(() => isUser.value || isEmployee.value);
// Candidates: active ones only, with their email and job (`search_candidates`), since
// the stock link search reads every Job Applicant.
const isCandidate = computed(() => props.doctype === LinkDocType.JOB_APPLICANT);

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
	() => opened.value && !isPerson.value && !isCandidate.value
);
const users = useCachedCall<Person[]>(
	"next_hire.api.people.search_users",
	() => ({
		txt: search.value,
		limit: props.limit,
		role: props.userRole || undefined,
		hiring_first: props.hiringFirst ? 1 : undefined,
	}),
	() => opened.value && isUser.value
);
type EmployeeResult = {
	employee: string;
	full_name: string;
	image: string | null;
	designation: string | null;
};
const employees = useCachedCall<EmployeeResult[]>(
	"next_hire.api.people.search_employees",
	() => ({ txt: search.value, limit: props.limit }),
	() => opened.value && isEmployee.value
);
type CandidateResult = {
	name: string;
	applicant_name: string;
	email: string | null;
	job_title: string | null;
};
const candidates = useCachedCall<CandidateResult[]>(
	"next_hire.api.candidates.search_candidates",
	() => ({ txt: search.value, limit: props.limit }),
	() => opened.value && isCandidate.value
);
const results = computed(() =>
	isUser.value ? users : isEmployee.value ? employees : isCandidate.value ? candidates : links
);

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
		// The designation tells interviewers apart; else the email, when it differs from the name.
		description: row.designation || (row.full_name !== row.user ? row.user : undefined),
		image: row.image,
	};
}

function fromEmployee(row: EmployeeResult): Option {
	return {
		label: row.full_name,
		value: row.employee,
		description: row.designation || row.employee,
		image: row.image,
	};
}

function fromCandidate(row: CandidateResult): Option {
	return {
		label: row.applicant_name,
		value: row.name,
		description: [row.email, row.job_title].filter(Boolean).join(" · ") || undefined,
	};
}

const rows = computed<Option[]>(() =>
	isUser.value
		? (users.data ?? []).map(fromUser)
		: isEmployee.value
		? (employees.data ?? []).map(fromEmployee)
		: isCandidate.value
		? (candidates.data ?? []).map(fromCandidate)
		: (links.data ?? []).map(fromLink)
);

// Every option seen, by value. The menu shows the selected value's label from its
// options, so a value picked from a search keeps its label once the search clears.
const seen = new Map<string, Option>();
watch(
	rows,
	(next) => {
		next.forEach((row) => seen.set(row.value, row));
		if (next.length)
			emit(
				"loaded",
				next.map((row) => row.value)
			);
	},
	{ immediate: true }
);

const current = computed<Option | null>(() => {
	if (!value.value) return null;
	return (
		seen.get(value.value) ?? {
			label: props.valueLabel || value.value,
			value: value.value,
			image: isPerson.value ? props.valueImage : undefined,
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
	const add = creatable.value ? [{ label: createLabel(props.doctype), value: CREATE }] : [];
	return [...none, ...list, ...add];
});

const selected = computed({
	get: () => value.value || (props.required ? null : NONE),
	set: (next: string | number | null | undefined) => {
		if (next === CREATE) return create();
		value.value = !next || next === NONE ? null : String(next);
	},
});
</script>

<template>
	<div class="flex w-full min-w-0 items-center gap-1" :class="attrs.class" :style="attrs.style">
		<Combobox
			v-bind="fieldAttrs"
			v-model="selected"
			v-model:query="query"
			:options="options"
			:filterable="false"
			:loading="results.pending || (results.fetching && Boolean(search))"
			:disabled="disabled"
			trigger="button"
			class="min-w-0 flex-1"
			:placeholder="placeholder"
			:empty-text="`No ${doctype} matches`"
			@update:open="onOpen"
		>
			<template v-if="isPerson || creatable" #item-prefix="{ item }">
				<span
					v-if="item.value === CREATE"
					class="lucide-plus size-4 text-ink-gray-6"
					aria-hidden="true"
				/>
				<UserAvatar
					v-else-if="isPerson && item.value !== NONE"
					size="sm"
					shape="circle"
					:image="item.image"
					:label="item.label"
				/>
			</template>
			<template v-if="itemSuffix" #item-suffix="{ item }">
				<span
					v-if="item.value !== NONE && itemSuffix(item.value)"
					class="shrink-0 text-sm font-medium text-ink-green-7"
					>{{ itemSuffix(item.value) }}</span
				>
			</template>
			<template v-if="itemSuffix && value && itemSuffix(value)" #suffix>
				<span class="shrink-0 text-sm font-medium text-ink-green-7">{{
					itemSuffix(value)
				}}</span>
			</template>
		</Combobox>
		<Button
			v-if="openRoute"
			icon="lucide-arrow-up-right"
			:route="openRoute"
			:title="`Open ${value} in Next Hire`"
			:aria-label="`Open ${value} in Next Hire`"
		/>
	</div>
</template>
