<script setup lang="ts">
import { computed, inject } from "vue";
import { Dropdown, sidebarCollapsedKey, type DropdownOptions } from "frappe-ui";
import { LOGO_PATH } from "../constants";

// The app menu at the top of the sidebar. Same markup as `UserDropdown` in
// Frappe CRM (Helpdesk matches it): 48px trigger, 32px logo, app name over the
// user name. frappe-ui `SidebarHeader` is smaller (28px logo, 40px trigger), so
// it does not line up with those apps.
defineProps<{
	userName?: string;
	options: DropdownOptions;
}>();

const collapsed = inject(
	sidebarCollapsedKey,
	computed(() => false)
);

const logoUrl = `${import.meta.env.BASE_URL}${LOGO_PATH}`;
</script>

<template>
	<Dropdown :options="options">
		<template #default="{ open }">
			<button
				type="button"
				class="flex h-12 items-center rounded-5 py-2 duration-300 ease-in-out"
				:class="
					collapsed
						? 'w-auto px-0'
						: open
						? 'w-full bg-surface-elevation-2 px-2 shadow-sm'
						: 'w-full px-2 hover:bg-surface-gray-2'
				"
			>
				<img :src="logoUrl" alt="NextHire" class="size-8 shrink-0 rounded-4" />
				<div
					class="flex flex-1 flex-col truncate text-start duration-300 ease-in-out"
					:class="
						collapsed
							? 'ms-0 w-0 overflow-hidden opacity-0'
							: 'ms-2 w-auto opacity-100'
					"
				>
					<div class="truncate text-base-medium leading-none text-ink-gray-9">
						NextHire
					</div>
					<div class="mt-1 truncate text-sm leading-none text-ink-gray-7">
						{{ userName }}
					</div>
				</div>
				<div
					class="duration-300 ease-in-out"
					:class="
						collapsed
							? 'ms-0 w-0 overflow-hidden opacity-0'
							: 'ms-2 w-auto opacity-100'
					"
				>
					<span class="lucide-chevron-down size-4 text-ink-gray-5" aria-hidden="true" />
				</div>
			</button>
		</template>
	</Dropdown>
</template>
