import { ref } from "vue";

// The Settings dialog, opened from the sidebar or from a page at a given panel
// (for example "Connect Google Calendar" opens Integrations). AppSidebar mounts it.

export const settingsOpen = ref(false);
export const settingsTab = ref("general");

export function openSettings(tab?: string): void {
  if (tab) settingsTab.value = tab;
  settingsOpen.value = true;
}
