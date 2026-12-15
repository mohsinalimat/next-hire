<script setup lang="ts">
import { computed, ref, useTemplateRef, watch, type ComponentPublicInstance } from "vue";
import { useRoute, type RouteLocationNormalizedLoaded } from "vue-router";
import { Button, DesktopShell, FrappeUIProvider } from "frappe-ui";
import AppSidebar from "./components/AppSidebar.vue";
import PageLoading from "./components/PageLoading.vue";
import RecordDialogHost from "./components/setup/RecordDialogHost.vue";
import { hasAppAccess, isLoaded } from "./data/boot";
import { appError } from "./data/error";
import ErrorPage from "./pages/ErrorPage.vue";
import NoAccess from "./pages/NoAccess.vue";
import { canOpen, routeLoading, router } from "./router";
import { isPhone, navOpen } from "./data/screen";
import { openKeptExport } from "./data/exports";

const route = useRoute();

const ready = ref(false);
// A failed first navigation is shown by router.onError, through appError.
router.isReady().then(
	() => (ready.value = true),
	() => {}
);

watch(
	() => route.query.export,
	(id) => {
		if (typeof id !== "string" || !id) return;
		const query = { ...route.query };
		delete query.export;
		router.replace({ query });
		openKeptExport(id);
	},
	{ immediate: true }
);

const showSidebar = computed(() => isLoaded() && route.meta.layout !== "blank");

const MAIN_ID = "main-content";
const shell = useTemplateRef<ComponentPublicInstance>("shell");
watch(
	() => shell.value?.$el as HTMLElement | undefined,
	(el) => {
		const main = el?.querySelector<HTMLElement>('[data-slot="desktop-shell-content"]');
		if (!main) return;
		main.id = MAIN_ID;
		main.setAttribute("role", "main");
		main.tabIndex = -1;
		main.classList.add("focus:outline-none");
	}
);

function skipToContent() {
	document.getElementById(MAIN_ID)?.focus();
}

function pageKey(current: RouteLocationNormalizedLoaded): string {
	return `${String(current.name)}:${JSON.stringify(current.params)}`;
}
</script>

<template>
	<FrappeUIProvider>
		<div
			class="h-screen bg-surface-base text-ink-gray-8"
			:class="{ 'nh-nav-button': isPhone && showSidebar }"
		>
			<a
				v-if="!appError && ready && hasAppAccess()"
				:href="`#${MAIN_ID}`"
				class="sr-only rounded-4 bg-surface-base text-base-medium text-ink-gray-9 shadow-lg focus:not-sr-only focus:fixed focus:px-3 focus:py-2 focus:left-2 focus:top-2 focus:z-50"
				@click.prevent="skipToContent"
			>
				Skip to content
			</a>
			<ErrorPage v-if="appError" :error="appError" />
			<NoAccess v-else-if="!hasAppAccess()" app />
			<PageLoading v-else-if="!ready" />
			<DesktopShell v-else ref="shell" :scroll="!routeLoading && !route.meta.fill">
				<template v-if="showSidebar" #sidebar>
					<AppSidebar />
					<Button
						v-if="isPhone"
						class="fixed start-2 top-2.5 z-30"
						variant="ghost"
						icon="lucide-menu"
						aria-label="Open menu"
						data-nav-button
						:aria-expanded="navOpen"
						@click="navOpen = true"
					/>
				</template>
				<PageLoading v-if="routeLoading" />
				<NoAccess
					v-else-if="!canOpen(route)"
					:page="route.meta.title ?? route.meta.nav?.label"
				/>
				<RouterView v-else v-slot="{ Component, route: current }">
					<component :is="Component" :key="pageKey(current)" />
				</RouterView>
			</DesktopShell>
			<RecordDialogHost v-if="ready && hasAppAccess()" />
		</div>
	</FrappeUIProvider>
</template>
