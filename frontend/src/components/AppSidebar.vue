<script setup lang="ts">
import { computed, ref, watch } from "vue";
import {
	Badge,
	KeyboardShortcut,
	ScrollArea,
	Sidebar,
	SidebarCollapseToggle,
	SidebarItem,
	call,
	toast,
	useColorScheme,
	useKeyboardShortcut,
} from "frappe-ui";
import AppMenu from "./AppMenu.vue";
import SidebarGroup from "./SidebarGroup.vue";
import SearchPalette from "./SearchPalette.vue";
import NotificationsSheet from "./NotificationsSheet.vue";
import AppSettings from "./settings/AppSettings.vue";
import { DESK_ROUTE, LOGIN_ROUTE } from "../constants";
import { boot } from "../data/boot";
import { useRoute, useRouter } from "vue-router";
import { navRoutes } from "../router";
import { openSettings, settingsOpen } from "../data/settingsDialog";
import { googleResult, type GoogleResult } from "../data/integrations";
import { startUnreadPolling, unreadCount } from "../data/notifications";
import { isPhone, navOpen } from "../data/screen";

const { resolvedColorScheme, toggleColorScheme } = useColorScheme();

const searchOpen = ref(false);
const settingsMounted = ref(false);

// The dialog mounts on first open, from here or from a page (`openSettings`).
watch(settingsOpen, (isOpen) => isOpen && (settingsMounted.value = true), { immediate: true });
// How long after the palette closes its dialog may still move focus back.
const FOCUS_RESTORE_MS = 1000;
let openedWithKeyboard = false;

function openSearch(event: MouseEvent) {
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
	{ label: "Settings", icon: "lucide-settings", onClick: () => openSettings() },
	{
		label: "Toggle theme",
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
const router = useRouter();

// Google sends the user back to the page they connected from with `?google=<result>`:
// Integrations opens there and shows how it went.
const GOOGLE_RESULTS: GoogleResult[] = ["connected", "denied", "expired", "failed"];
watch(
	() => route.query.google,
	(value) => {
		if (!GOOGLE_RESULTS.includes(value as GoogleResult)) return;
		googleResult.value = value as GoogleResult;
		if (value === "connected") toast.success("Google Calendar connected");
		openSettings("integrations");
		const query = { ...route.query };
		delete query.google;
		router.replace({ query });
	},
	{ immediate: true }
);

function isActive(item: NavItem): boolean {
	return route.name === item.name || route.meta.navParent === item.name;
}

const COLLAPSED_KEY = "next-hire:sidebar-collapsed";
const SECTION_ICONS: Record<string, string> = {
	Planning: "lucide-calendar-range",
	Analytics: "lucide-chart-column",
	Setup: "lucide-wrench",
};
const COLLAPSED_BY_DEFAULT = ["Setup"];
const collapsed = ref<Record<string, boolean>>(readCollapsed());

function readCollapsed(): Record<string, boolean> {
	try {
		const saved = JSON.parse(localStorage.getItem(COLLAPSED_KEY) ?? "null");
		if (saved && typeof saved === "object" && !Array.isArray(saved)) return saved;
	} catch {
		// Blocked or broken storage: start with the defaults.
	}
	return Object.fromEntries(COLLAPSED_BY_DEFAULT.map((label) => [label, true]));
}

function setCollapsed(label: string, value: boolean) {
	collapsed.value = { ...collapsed.value, [label]: value };
	try {
		localStorage.setItem(COLLAPSED_KEY, JSON.stringify(collapsed.value));
	} catch {
		// The choice lasts until the page reloads.
	}
}

function isCollapsed(label: string): boolean {
	return Boolean(collapsed.value[label]);
}

watch(
	() => route.name,
	() => {
		const section = sections.find((group) => group.items.some(isActive));
		if (section && isCollapsed(section.label)) setCollapsed(section.label, false);
	},
	{ immediate: true }
);

const notificationsOpen = ref(false);
const sidebar = ref<{ $el: HTMLElement } | null>(null);
const sheetLeft = ref(0);
function toggleNotifications() {
	if (isPhone.value) navOpen.value = false;
	sheetLeft.value = isPhone.value ? 0 : sidebar.value?.$el.getBoundingClientRect().right ?? 0;
	notificationsOpen.value = !notificationsOpen.value;
}

const drawer = ref<HTMLElement | null>(null);
watch(
	() => route.fullPath,
	() => (navOpen.value = false)
);
watch(isPhone, (phone) => !phone && (navOpen.value = false));
// The page behind is inert while the drawer is open, so Tab stays in the drawer.
watch(navOpen, (open) => {
	document.getElementById("main-content")?.toggleAttribute("inert", open);
	if (open) setTimeout(() => drawer.value?.focus());
	else if (isPhone.value) document.querySelector<HTMLElement>("[data-nav-button]")?.focus();
});
function closeOnLink(event: MouseEvent) {
	if ((event.target as HTMLElement).closest("a")) navOpen.value = false;
}
startUnreadPolling();

async function logout() {
	await call("logout");
	window.location.href = LOGIN_ROUTE;
}
</script>

<template>
	<Transition
		enter-active-class="transition-opacity duration-200"
		leave-active-class="transition-opacity duration-200"
		enter-from-class="opacity-0"
		leave-to-class="opacity-0"
	>
		<div
			v-if="isPhone && navOpen"
			class="fixed inset-0 z-40 bg-black/40"
			aria-hidden="true"
			@click="navOpen = false"
		/>
	</Transition>
	<div
		ref="drawer"
		:class="
			isPhone
				? [
						'fixed inset-y-0 start-0 z-50 bg-surface-base shadow-xl transition-[transform,visibility] duration-200 focus:outline-none',
						navOpen ? 'translate-x-0' : 'invisible -translate-x-full',
				  ]
				: 'contents'
		"
		:role="isPhone ? 'dialog' : undefined"
		:aria-modal="isPhone ? 'true' : undefined"
		:aria-label="isPhone ? 'Menu' : undefined"
		:tabindex="isPhone ? -1 : undefined"
		@keydown.esc="navOpen = false"
		@click="isPhone && closeOnLink($event)"
	>
		<Sidebar
			ref="sidebar"
			v-bind="isPhone ? { collapsed: false } : {}"
			class="border-e border-outline-gray-1"
		>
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
							:active="notificationsOpen"
							@click="toggleNotifications"
						>
							<template v-if="unreadCount" #suffix>
								<Badge
									class="me-1"
									theme="blue"
									:label="unreadCount > 99 ? '99+' : String(unreadCount)"
									:aria-label="`${unreadCount} unread`"
								/>
							</template>
						</SidebarItem>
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

					<div class="mt-0.5 flex flex-col gap-0.5">
						<SidebarGroup
							v-for="section in sections"
							:key="section.label"
							:label="section.label"
							:icon="SECTION_ICONS[section.label] ?? 'lucide-folder'"
							:items="
								section.items.map((item) => ({ ...item, active: isActive(item) }))
							"
							:collapsed="isCollapsed(section.label)"
							@update:collapsed="(value: boolean) => setCollapsed(section.label, value)"
						/>
					</div>
				</ScrollArea>

				<div v-if="!isPhone" class="mt-auto flex flex-col gap-2">
					<SidebarCollapseToggle />
				</div>
			</div>
		</Sidebar>
	</div>

	<SearchPalette v-model:open="searchOpen" />
	<NotificationsSheet v-model:open="notificationsOpen" :left="sheetLeft" />
	<AppSettings v-if="settingsMounted" v-model:open="settingsOpen" />
</template>
