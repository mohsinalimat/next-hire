<script setup lang="ts">
import { computed, ref, watch } from "vue";
import {
	KeyboardShortcut,
	ScrollArea,
	Sidebar,
	SidebarCollapseToggle,
	SidebarItem,
	SidebarLabel,
	call,
	toast,
	useColorScheme,
	useKeyboardShortcut,
} from "frappe-ui";
import AppMenu from "./AppMenu.vue";
import SearchPalette from "./SearchPalette.vue";
import AppSettings from "./settings/AppSettings.vue";
import { DESK_ROUTE, DocType, LOGIN_ROUTE } from "../constants";
import { boot, canRead } from "../data/boot";
import { useRoute } from "vue-router";
import { navRoutes } from "../router";

const { resolvedColorScheme, toggleColorScheme } = useColorScheme();

const searchOpen = ref(false);
const settingsOpen = ref(false);
// The dialog mounts on first open, so pages do not load the settings they never show.
const settingsMounted = ref(false);
const showSettings = canRead(DocType.NEXT_HIRE_SETTINGS);

function openSettings() {
	settingsMounted.value = true;
	settingsOpen.value = true;
}
// How long after the palette closes its dialog may still move focus back.
const FOCUS_RESTORE_MS = 1000;
let openedWithKeyboard = false;

function openSearch(event: MouseEvent) {
	// A click has detail 0 when Enter or Space activated the item.
	openedWithKeyboard = event.detail === 0;
	searchOpen.value = true;
}

useKeyboardShortcut({
	combo: "Mod+K",
	description: "Search candidates and jobs",
	allowInInput: true,
	handler: () => {
		openedWithKeyboard = false;
		searchOpen.value = true;
	},
});

watch(searchOpen, (open) => {
	if (open || openedWithKeyboard) return;
	const onFocus = (event: FocusEvent) => {
		const target = event.target as HTMLElement | null;
		if (target?.closest("[data-search-trigger]")) target.blur();
	};
	document.addEventListener("focusin", onFocus);
	setTimeout(() => document.removeEventListener("focusin", onFocus), FOCUS_RESTORE_MS);
});

const menuItems = computed(() => [
	{
		label: "Open Desk",
		icon: "lucide-app-window",
		onClick: () => window.open(DESK_ROUTE, "_blank", "noopener"),
	},
	{
		label: resolvedColorScheme.value === "dark" ? "Light mode" : "Dark mode",
		icon: resolvedColorScheme.value === "dark" ? "lucide-sun" : "lucide-moon",
		onClick: toggleColorScheme,
	},
	{ label: "Log out", icon: "lucide-log-out", onClick: logout },
]);

interface NavItem {
	name: string;
	label: string;
	icon: string;
	route: string;
	section?: string;
}

const navItems: NavItem[] = navRoutes().map((route) => ({
	name: String(route.name),
	route: route.path,
	...route.meta!.nav!,
}));
const mainItems = navItems.filter((item) => !item.section);
const sections = (() => {
	const groups = new Map<string, NavItem[]>();
	for (const item of navItems) {
		if (!item.section) continue;
		groups.set(item.section, [...(groups.get(item.section) ?? []), item]);
	}
	return [...groups].map(([label, items]) => ({ label, items }));
})();

const route = useRoute();

function isActive(item: NavItem): boolean {
	return route.name === item.name || route.meta.navParent === item.name;
}

function comingSoon(feature: string) {
	toast.info(`${feature} is coming soon.`);
}

async function logout() {
	await call("logout");
	window.location.href = LOGIN_ROUTE;
}
</script>

<template>
	<Sidebar class="border-e border-outline-gray-1">
		<div class="flex h-full flex-col p-2">
			<AppMenu :user-name="boot.fullName" :options="menuItems" />

			<ScrollArea class="-mx-2 mt-2 min-h-0 flex-1" viewport-class="px-2">
				<div class="flex flex-col gap-0.5">
					<SidebarItem
						label="Search"
						icon="lucide-search"
						data-search-trigger
						@click="openSearch"
					>
						<template #suffix>
							<KeyboardShortcut combo="Mod+K" class="me-2 text-ink-gray-5" />
						</template>
					</SidebarItem>
					<SidebarItem
						label="Notifications"
						icon="lucide-bell"
						@click="comingSoon('Notifications')"
					/>
				</div>

				<div class="mt-4 flex flex-col gap-0.5">
					<SidebarItem
						v-for="item in mainItems"
						:key="item.name"
						:label="item.label"
						:icon="item.icon"
						:route="item.route"
						:active="isActive(item)"
					/>
				</div>

				<template v-for="section in sections" :key="section.label">
					<SidebarLabel divider class="my-1 mt-4 select-none">
						<span class="text-sm font-medium">{{ section.label }}</span>
					</SidebarLabel>
					<div class="flex flex-col gap-0.5">
						<SidebarItem
							v-for="item in section.items"
							:key="item.name"
							:label="item.label"
							:icon="item.icon"
							:route="item.route"
							:active="isActive(item)"
						/>
					</div>
				</template>
			</ScrollArea>

			<div class="mt-auto flex flex-col gap-2">
				<SidebarItem
					v-if="showSettings"
					label="Settings"
					icon="lucide-settings"
					@click="openSettings"
				/>
				<SidebarCollapseToggle />
			</div>
		</div>
	</Sidebar>

	<SearchPalette v-model:open="searchOpen" />
	<AppSettings v-if="settingsMounted" v-model:open="settingsOpen" />
</template>
