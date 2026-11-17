<script setup lang="ts" generic="T extends Record<string, unknown>">
import { computed, ref, watch, type Directive } from "vue";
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
	/**
	 * Numbers are "right" (counts, amounts, days, sizes) or "center" (a short visual
	 * such as stars). Text and dates stay "left". Right and center cells use tabular figures.
	 */
	align?: "left" | "right" | "center";
};

const JUSTIFY = {
	left: "",
	right: "justify-end text-right tabular-nums",
	center: "justify-center text-center tabular-nums",
};
const SKELETON_JUSTIFY = { left: "", right: "justify-self-end", center: "justify-self-center" };

const props = withDefaults(
	defineProps<{
		columns: DataTableColumn[];
		rows: T[];
		rowKey?: string;
		/** Where a row leads: a route object for an app page, or a URL string (Desk), which
		 * opens in a new tab. Gets the row's place in `rows` too. */
		rowRoute?: (row: T, index: number) => string | object;
		/**
		 * The accessible name of the row link and checkbox. Default: the first column's
		 * value, else the `rowKey` value.
		 */
		rowLabel?: (row: T) => string;
		/** Remembers resized widths in this browser, under this key. */
		storageKey?: string;
		/** Smallest width a column can be resized to, in px. */
		minWidth?: number;
		/** The table's minimum width, so narrow windows scroll sideways. */
		minTableWidth?: string;
		/** Classes of every row. Default: `h-12`, or none with `rowHeight`. */
		rowClass?: string;
		/**
		 * A fixed row height in px. It turns on virtual rows: only the rows near the
		 * visible part mount, so a list of 2500 rows draws as fast as one of 20. Use
		 * it for a long list whose rows have one height. Without it, `rowClass` sizes rows.
		 */
		rowHeight?: number;
		loading?: boolean;
		refreshing?: boolean;
		error?: string | null;
		emptyTitle: string;
		emptyDescription?: string;
		/** Skeleton rows while loading. They are clipped to the table height. */
		skeletonRows?: number;
		/** Skeleton row height in px, close to the real rows. */
		skeletonRowHeight?: number;
		/** A checkbox on every row and select-all in the header. Bind `v-model:selection`. */
		selectable?: boolean;
	}>(),
	{
		rowKey: "name",
		rowRoute: undefined,
		rowLabel: undefined,
		storageKey: undefined,
		minWidth: 48,
		minTableWidth: "100%",
		rowClass: undefined,
		rowHeight: undefined,
		error: null,
		emptyDescription: undefined,
		skeletonRows: 30,
		skeletonRowHeight: 48,
		selectable: false,
	}
);

/** The `rowKey` values of the checked rows, when `selectable`. */
const selection = defineModel<string[]>("selection", { default: () => [] });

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
const CHECKBOX_PX = 32;
const REM_PX = 16;

function minimumPx(track: string): number {
	const lower = track.match(/^minmax\(([^,]+),/)?.[1] ?? track;
	const size = parseFloat(lower);
	if (Number.isNaN(size)) return 0;
	return lower.trim().endsWith("rem") ? size * REM_PX : size;
}

const tableMinWidth = computed(() => {
	const columns = tracks.value.reduce((sum, track) => sum + minimumPx(track), 0);
	const gaps =
		COLUMN_GAP_PX * Math.max(tracks.value.length - 1, 0) +
		ROW_PADDING_PX +
		(props.selectable ? CHECKBOX_PX : 0);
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

function rowName(row: T): string {
	if (props.rowLabel) return props.rowLabel(row);
	return String(row[props.columns[0].key] || row[props.rowKey] || "");
}

const vCheckboxLabel: Directive<HTMLElement, string> = {
	mounted: setCheckboxLabel,
	updated: setCheckboxLabel,
};
function setCheckboxLabel(el: HTMLElement, { value }: { value: string }) {
	el.querySelector(":scope > [data-slot='list-row-checkbox']")?.setAttribute(
		"aria-label",
		value
	);
}

const routes = computed(() =>
	props.rowRoute
		? new Map(
				props.rows.map((row, index) => [
					row[props.rowKey as keyof T],
					props.rowRoute!(row, index),
				])
		  )
		: null
);
function routeOf(row: T): string | object {
	return routes.value?.get(row[props.rowKey as keyof T]) ?? "";
}

function isUrl(route: string | object): route is string {
	return typeof route === "string";
}

const scroller = ref<HTMLElement | null>(null);
watch(
	() => [props.rows.length, String(props.rows[0]?.[props.rowKey] ?? "")] as const,
	([length, first], [oldLength, oldFirst]) => {
		if (scroller.value && (length < oldLength || first !== oldFirst)) {
			scroller.value.scrollTop = 0;
		}
	}
);

const showSkeleton = computed(() => props.loading || Boolean(props.error) || !props.rows.length);
const BAR_WIDTHS = ["w-3/4", "w-1/2", "w-2/3", "w-2/5"];
</script>

<template>
	<div
		ref="scroller"
		tabindex="0"
		class="flex min-h-0 flex-1 flex-col overflow-auto focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-outline-gray-3"
	>
		<List
			v-model:selection="selection"
			:selectable="selectable"
			:columns="tracks"
			:row-height="rowHeight"
			class="shrink-0 text-base list-gap-4 list-row-px-3"
			:style="{ minWidth: tableMinWidth }"
		>
			<ListHeader class="sticky top-0 z-10 bg-[var(--nh-card-bg,var(--surface-base))]">
				<ListHeaderCell
					v-for="column in columns"
					:key="column.key"
					:title="column.label || undefined"
					class="group/cell relative overflow-visible"
					:class="JUSTIFY[column.align ?? 'left']"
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

			<ListRows
				v-if="!showSkeleton"
				v-slot="{ item, value }"
				:items="rows"
				:row-key="rowKey"
				:virtual="Boolean(rowHeight)"
			>
				<ListRow
					v-checkbox-label="`Select ${rowName(item as T)}`"
					:value="selectable ? value : undefined"
					class="rounded-4 text-ink-gray-7 transition-opacity"
					:class="[
						rowClass ?? (rowHeight ? '' : 'h-12'),
						rowRoute ? 'hover:bg-surface-gray-1 active:bg-surface-gray-2' : '',
						refreshing ? 'opacity-40' : '',
					]"
				>
					<template v-if="rowRoute">
						<a
							v-if="isUrl(routeOf(item as T))"
							:href="routeOf(item as T) as string"
							target="_blank"
							rel="noopener"
							class="absolute inset-0 rounded-4"
							:aria-label="rowName(item as T)"
							@click.stop
						/>
						<RouterLink
							v-else
							:to="routeOf(item as T)"
							class="absolute inset-0 rounded-4"
							:aria-label="rowName(item as T)"
							@click.stop
						/>
					</template>
					<ListCell
						v-for="column in columns"
						:key="column.key"
						:class="JUSTIFY[column.align ?? 'left']"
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
						height: `${rowHeight ?? skeletonRowHeight}px`,
					}"
				>
					<span
						v-for="(column, cell) in columns"
						:key="column.key"
						class="h-3 rounded-1 bg-surface-gray-2"
						:class="
							column.align && column.align !== 'left'
								? ['w-8', SKELETON_JUSTIFY[column.align]]
								: BAR_WIDTHS[(index + cell) % BAR_WIDTHS.length]
						"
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
