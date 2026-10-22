<script setup lang="ts">
import { computed } from "vue";
import { Badge } from "frappe-ui";
import DataTable, { type DataTableColumn } from "../../../components/DataTable.vue";
import { shortDate } from "../../../data/format";
import { fileSize, useCandidateCall, type Documents } from "../utils/api";

const props = defineProps<{ name: string }>();

const COLUMNS: DataTableColumn[] = [
	{ key: "name", label: "Name", width: "minmax(12rem,2fr)" },
	{ key: "type", label: "Type", width: "minmax(6rem,1fr)" },
	{ key: "added", label: "Added", width: "7rem" },
	{ key: "size", label: "Size", width: "6rem", align: "right" },
];

const documents = useCandidateCall<Documents>("get_documents", () => ({ name: props.name }));

type Row = {
	name: string;
	label: string;
	url: string;
	type: string;
	added: string | null;
	size: number | null;
	link: boolean;
};

// The resume link, when set, is listed with the files.
const rows = computed<Row[]>(() => {
	const data = documents.data;
	if (!data) return [];
	const rows: Row[] = data.rows.map((file) => ({
		name: file.name,
		label: file.file_name,
		url: file.file_url,
		type: file.is_resume ? "Resume" : "File",
		added: file.added_on,
		size: file.size,
		link: false,
	}));
	if (data.resume_link)
		rows.push({
			name: "resume_link",
			label: data.resume_link,
			url: data.resume_link,
			type: "Link",
			added: null,
			size: null,
			link: true,
		});
	return rows;
});

const TYPE_THEMES: Record<string, "blue" | "gray"> = { Resume: "blue" };
</script>

<template>
	<div class="flex flex-col gap-4">
		<h2 class="text-lg font-medium text-ink-gray-9">
			Documents
			<span v-if="documents.data" class="text-ink-gray-5">{{ rows.length }}</span>
		</h2>
		<DataTable
			:columns="COLUMNS"
			:rows="rows"
			:row-route="(row: Row) => row.url"
			:row-label="(row: Row) => row.label"
			:loading="documents.pending"
			:refreshing="documents.refreshing"
			:error="documents.error?.message"
			:skeleton-rows="3"
			empty-title="No documents"
			empty-description="Files attached to the candidate in Desk show here."
		>
			<template #cell="{ column, row }">
				<span v-if="column.key === 'name'" class="flex min-w-0 items-center gap-2">
					<span
						class="flex size-6.5 shrink-0 items-center justify-center rounded-4 bg-surface-gray-2 text-ink-gray-6"
						aria-hidden="true"
					>
						<span
							:class="row.link ? 'lucide-link' : 'lucide-file-text'"
							class="size-3.5"
						/>
					</span>
					<span class="truncate text-ink-gray-9" :title="row.label">{{
						row.label
					}}</span>
				</span>
				<Badge
					v-else-if="column.key === 'type'"
					:theme="TYPE_THEMES[row.type] ?? 'gray'"
					:label="row.type"
				/>
				<span v-else-if="column.key === 'added'" class="text-sm text-ink-gray-6">
					{{ row.added ? shortDate(row.added) : "—" }}
				</span>
				<span
					v-else-if="column.key === 'size'"
					class="text-sm tabular-nums text-ink-gray-6"
				>
					{{ row.size ? fileSize(row.size) : "—" }}
				</span>
			</template>
		</DataTable>
	</div>
</template>
