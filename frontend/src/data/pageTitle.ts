import { getCurrentScope, onScopeDispose, ref, watchEffect } from "vue";
import type { Router } from "vue-router";
import { APP_NAME } from "../constants";

const recordTitle = ref<string | null>(null);
let owner: symbol | null = null;

export function installPageTitle(router: Router): void {
  watchEffect(() => {
    const { meta } = router.currentRoute.value;
    const page = recordTitle.value || meta.title || meta.nav?.label;
    document.title = page ? `${page} - ${APP_NAME}` : APP_NAME;
  });
}

export function useRecordTitle(source: () => string | null | undefined): void {
  const self = Symbol("record title");
  owner = self;
  watchEffect(() => {
    if (owner === self) recordTitle.value = source() || null;
  });
  if (!getCurrentScope()) return;
  onScopeDispose(() => {
    if (owner !== self) return;
    owner = null;
    recordTitle.value = null;
  });
}
