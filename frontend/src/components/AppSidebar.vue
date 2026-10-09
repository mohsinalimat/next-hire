<script setup lang="ts">
import { computed, ref } from "vue";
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
import { LOGIN_ROUTE } from "../constants";
import { boot } from "../data/boot";
import { navRoutes } from "../router";

const { resolvedColorScheme, toggleColorScheme } = useColorScheme();

const searchOpen = ref(false);
useKeyboardShortcut({
	combo: "Mod+K",
	description: "Search candidates and jobs",
	allowInInput: true,
	handler: () => (searchOpen.value = true),
});

const menuItems = computed(() => [
	{
		label: "Open Desk",
		icon: "lucide-app-window",
		onClick: () => (window.location.href = "/desk"),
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
					<SidebarItem label="Search" icon="lucide-search" @click="searchOpen = true">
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
						/>
					</div>
				</template>
			</ScrollArea>

			<div class="mt-auto flex flex-col gap-2">
				<SidebarCollapseToggle />
			</div>
		</div>
	</Sidebar>

	<SearchPalette v-model:open="searchOpen" />
</template>
