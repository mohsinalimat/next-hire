<script setup lang="ts" generic="T extends Record<string, unknown>">
import { computed, ref, watch } from "vue";
import { Spinner } from "frappe-ui";
import { List, ListCell, ListHeader, ListHeaderCell, ListRow, ListRows } from "frappe-ui/list";
import EmptyState from "./state/EmptyState.vue";

/**
 * A data table with resizable columns, sticky header, and support for loading and empty states.
 * Give the table a parent with a height (for example `min-h-0 flex-1`) to make
 * only the rows scroll. In a card it takes the height of its rows.
 */

export type DataTableColumn = {
	key: string;
	label: string;
	/** A grid track: "12rem", or "minmax(15rem,2fr)" for a column that takes the free space. */
	width: string;
	/** The narrowest this column can be resized to, in px, for content that must fit (stars). */
	minWidth?: number;
	align?: "left" | "right";
};

const props = withDefaults(
	defineProps<{
		columns: DataTableColumn[];
		rows: T[];
		rowKey?: string;
		/** Where a row leads: a route object for an app page, or a URL string (Desk), which opens in a new tab. */
		rowRoute?: (row: T) => string | object;
		/** The accessible name of the row link. Default: the first column's value. */
		rowLabel?: (row: T) => string;
		/** Remembers resized widths in this browser, under this key. */
		storageKey?: string;
		/** Smallest width a column can be resized to, in px. */
		minWidth?: number;
		/** The table's minimum width, so narrow windows scroll sideways. */
		minTableWidth?: string;
		rowClass?: string;
		loading?: boolean;
		refreshing?: boolean;
		error?: string | null;
		emptyTitle: string;
		emptyDescription?: string;
		/** Skeleton rows while loading. They are clipped to the table height. */
		skeletonRows?: number;
		/** Skeleton row height in px, close to the real rows. */
		skeletonRowHeight?: number;
	}>(),
	{
		rowKey: "name",
		rowRoute: undefined,
		rowLabel: undefined,
		storageKey: undefined,
		minWidth: 48,
		minTableWidth: "100%",
		rowClass: "h-12",
		error: null,
		emptyDescription: undefined,
		skeletonRows: 30,
		skeletonRowHeight: 48,
	}
);

defineSlots<{
	/** One cell. Put `class="relative"` on a button inside it, so it sits above the row link. */
	cell?: (props: { column: DataTableColumn; row: T }) => unknown;
}>();

const STORAGE_PREFIX = "next-hire:column-widths:v2:";

function savedWidths(): Record<string, string> {
	if (!props.storageKey) return {};
	try {
		return JSON.parse(window.localStorage.getItem(STORAGE_PREFIX + props.storageKey) || "{}");
	} catch {
		return {};
	}
}

function saveWidths() {
	if (!props.storageKey) return;
	try {
		window.localStorage.setItem(
			STORAGE_PREFIX + props.storageKey,
			JSON.stringify(widths.value)
		);
	} catch {
		// Private windows can block storage. The width still applies for this visit.
	}
}

const widths = ref<Record<string, string>>(savedWidths());
watch(
	() => props.storageKey,
	() => (widths.value = savedWidths())
);

const tracks = computed(() => {
	const sized = props.columns.map((column) => {
		const saved = widths.value[column.key];
		// A width saved before the column had its minimum is raised to it.
		if (saved && column.minWidth && parseFloat(saved) < column.minWidth)
			return `${column.minWidth}px`;
		return saved ?? column.width;
	});
	if (sized.some((track) => track.includes("fr"))) return sized;
	const last = props.columns.map((column) => column.width.includes("fr")).lastIndexOf(true);
	if (last >= 0) sized[last] = `minmax(${sized[last]},1fr)`;
	return sized;
});

const COLUMN_GAP_PX = 16;
const ROW_PADDING_PX = 24;
const REM_PX = 16;

function minimumPx(track: string): number {
	const lower = track.match(/^minmax\(([^,]+),/)?.[1] ?? track;
	const size = parseFloat(lower);
	if (Number.isNaN(size)) return 0;
	return lower.trim().endsWith("rem") ? size * REM_PX : size;
}

const tableMinWidth = computed(() => {
	const columns = tracks.value.reduce((sum, track) => sum + minimumPx(track), 0);
	const gaps = COLUMN_GAP_PX * Math.max(tracks.value.length - 1, 0) + ROW_PADDING_PX;
	return `max(100%, ${props.minTableWidth}, ${Math.ceil(columns + gaps)}px)`;
});

const resizing = ref<string | null>(null);

function startResize(event: PointerEvent, key: string) {
	const column = props.columns.find((item) => item.key === key);
	// The handle renders inside the cell's label span, so find the cell itself.
	const cell = (event.currentTarget as HTMLElement).closest("[data-slot='list-header-cell']");
	if (!cell) return;
	const startX = event.clientX;
	const startWidth = cell.getBoundingClientRect().width;
	document.body.classList.add("cursor-col-resize", "select-none");
	resizing.value = key;

	const onMove = (move: PointerEvent) => {
		const least = Math.max(props.minWidth, column?.minWidth ?? 0);
		const width = Math.max(least, Math.round(startWidth + move.clientX - startX));
		widths.value = { ...widths.value, [key]: `${width}px` };
	};
	const onUp = () => {
		document.body.classList.remove("cursor-col-resize", "select-none");
		resizing.value = null;
		window.removeEventListener("pointermove", onMove);
		window.removeEventListener("pointerup", onUp);
		saveWidths();
	};
	window.addEventListener("pointermove", onMove);
	window.addEventListener("pointerup", onUp);
}

function resetWidth(key: string) {
	const rest = { ...widths.value };
	delete rest[key];
	widths.value = rest;
	saveWidths();
}

function linkLabel(row: T): string {
	if (props.rowLabel) return props.rowLabel(row);
	return String((row as Record<string, unknown>)[props.columns[0].key] ?? "");
}

function isUrl(route: string | object): route is string {
	return typeof route === "string";
}

const showSkeleton = computed(() => props.loading || Boolean(props.error) || !props.rows.length);
const BAR_WIDTHS = ["w-3/4", "w-1/2", "w-2/3", "w-2/5"];
</script>

<template>
	<div class="flex min-h-0 flex-1 flex-col overflow-auto">
		<List
			:columns="tracks"
			class="shrink-0 text-base list-gap-4 list-row-px-3"
			:style="{ minWidth: tableMinWidth }"
		>
			<ListHeader class="sticky top-0 z-10 bg-surface-base">
				<ListHeaderCell
					v-for="column in columns"
					:key="column.key"
					class="group/cell relative overflow-visible"
					:class="column.align === 'right' ? 'justify-end' : ''"
				>
					{{ column.label }}
					<span
						v-if="column.label"
						role="separator"
						aria-orientation="vertical"
						:aria-label="`Resize ${column.label}`"
						class="group/grip absolute -right-2.5 top-0 z-10 flex h-full w-2 cursor-col-resize items-center justify-center"
						@pointerdown.prevent="startResize($event, column.key)"
						@dblclick="resetWidth(column.key)"
					>
						<span
							class="h-4 rounded-full transition-all duration-150"
							:class="
								resizing === column.key
									? 'h-5 w-[3px] bg-surface-gray-7'
									: 'w-0.5 bg-surface-gray-4 opacity-0 group-hover/cell:opacity-100 group-hover/grip:bg-surface-gray-6'
							"
						/>
					</span>
				</ListHeaderCell>
			</ListHeader>

			<ListRows v-if="!showSkeleton" v-slot="{ item }" :items="rows" :row-key="rowKey">
				<ListRow
					class="rounded-[10px] text-ink-gray-7 transition-opacity"
					:class="[
						rowClass,
						rowRoute ? 'hover:bg-surface-gray-1 active:bg-surface-gray-2' : '',
						refreshing ? 'opacity-40' : '',
					]"
				>
					<template v-if="rowRoute">
						<a
							v-if="isUrl(rowRoute(item as T))"
							:href="rowRoute(item as T) as string"
							target="_blank"
							rel="noopener"
							class="absolute inset-0 rounded-[10px]"
							:aria-label="linkLabel(item as T)"
						/>
						<RouterLink
							v-else
							:to="rowRoute(item as T)"
							class="absolute inset-0 rounded-[10px]"
							:aria-label="linkLabel(item as T)"
						/>
					</template>
					<ListCell
						v-for="column in columns"
						:key="column.key"
						:class="column.align === 'right' ? 'justify-end' : ''"
					>
						<slot name="cell" :column="column" :row="item as T">
							<span class="truncate">{{ item[column.key] ?? "—" }}</span>
						</slot>
					</ListCell>
				</ListRow>
			</ListRows>
		</List>

		<div
			v-if="showSkeleton"
			class="relative min-h-0 flex-1 overflow-hidden"
			:style="{ minWidth: tableMinWidth }"
			:aria-busy="loading || refreshing"
		>
			<div
				aria-hidden="true"
				class="pointer-events-none select-none"
				:class="loading || refreshing ? 'motion-safe:animate-pulse' : 'opacity-70'"
			>
				<div
					v-for="index in skeletonRows"
					:key="index"
					class="grid items-center gap-4 border-b border-outline-gray-1 px-3"
					:style="{
						gridTemplateColumns: tracks.join(' '),
						height: `${skeletonRowHeight}px`,
					}"
				>
					<span
						v-for="(column, cell) in columns"
						:key="column.key"
						class="h-3 rounded-1 bg-surface-gray-2"
						:class="BAR_WIDTHS[(index + cell) % BAR_WIDTHS.length]"
					/>
				</div>
			</div>
			<span v-if="loading || refreshing" role="status" class="sr-only">Loading</span>
			<EmptyState v-else-if="error" title="Could not load this table" :description="error" />
			<EmptyState v-else :title="emptyTitle" :description="emptyDescription" />
		</div>

		<span
			v-else-if="refreshing"
			role="status"
			class="pointer-events-none sticky bottom-1/2 flex justify-center text-ink-gray-6"
		>
			<Spinner size="md" />
			<span class="sr-only">Updating</span>
		</span>
	</div>
</template>
