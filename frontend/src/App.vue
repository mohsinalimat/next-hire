<script setup lang="ts">
import { computed, ref } from "vue";
import { useRoute } from "vue-router";
import { DesktopShell, FrappeUIProvider } from "frappe-ui";
import AppSidebar from "./components/AppSidebar.vue";
import PageLoading from "./components/PageLoading.vue";
import { hasAppAccess, isLoaded } from "./data/boot";
import { appError } from "./data/error";
import ErrorPage from "./pages/ErrorPage.vue";
import NoAccess from "./pages/NoAccess.vue";
import { canOpen, routeLoading, router } from "./router";

const route = useRoute();

const ready = ref(false);
// A failed first navigation is shown by router.onError, through appError.
router.isReady().then(
	() => (ready.value = true),
	() => {}
);

const showSidebar = computed(() => isLoaded() && route.meta.layout !== "blank");
</script>

<template>
	<FrappeUIProvider>
		<div class="h-screen bg-surface-base text-ink-gray-8">
			<ErrorPage v-if="appError" :error="appError" />
			<NoAccess v-else-if="!hasAppAccess()" app />
			<PageLoading v-else-if="!ready" />
			<DesktopShell v-else :scroll="!routeLoading && !route.meta.fill">
				<template v-if="showSidebar" #sidebar>
					<AppSidebar />
				</template>
				<PageLoading v-if="routeLoading" />
				<NoAccess
					v-else-if="!canOpen(route)"
					:page="route.meta.title ?? route.meta.nav?.label"
				/>
				<RouterView v-else v-slot="{ Component, route: current }">
					<component
						:is="Component"
						:key="current.meta.setup ? String(current.name) : undefined"
					/>
				</RouterView>
			</DesktopShell>
		</div>
	</FrappeUIProvider>
</template>
