<script setup lang="ts">
import { computed, inject, useId } from "vue";
import { SidebarItem, sidebarCollapsedKey } from "frappe-ui";

defineProps<{
	label: string;
	icon: string;
	items: { name: string; label: string; icon: string; route: string; active: boolean }[];
}>();
const collapsed = defineModel<boolean>("collapsed", { required: true });

const sidebarCollapsed = inject(
	sidebarCollapsedKey,
	computed(() => false)
);
const bodyId = useId();
</script>

<template>
	<div class="flex flex-col gap-0.5">
		<hr v-if="sidebarCollapsed" class="mx-2 my-1.5 border-outline-gray-2" />
		<SidebarItem
			v-else
			:label="label"
			:icon="icon"
			:aria-expanded="!collapsed"
			:aria-controls="bodyId"
			@click="collapsed = !collapsed"
		>
			<template #suffix>
				<span
					class="lucide-chevron-down me-2 size-4 text-ink-gray-5 transition-transform duration-200"
					:class="collapsed ? '-rotate-90' : ''"
					aria-hidden="true"
				/>
			</template>
		</SidebarItem>
		<div v-show="!collapsed || sidebarCollapsed" :id="bodyId" class="flex flex-col gap-0.5">
			<SidebarItem
				v-for="item in items"
				:key="item.name"
				:label="item.label"
				:icon="sidebarCollapsed ? item.icon : undefined"
				:route="item.route"
				:active="item.active"
			>
				<template v-if="!sidebarCollapsed" #prefix>
					<span class="size-4" aria-hidden="true" />
				</template>
			</SidebarItem>
		</div>
	</div>
</template>
