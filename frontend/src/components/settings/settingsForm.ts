import { computed, ref, watch, type Ref } from "vue";
import { saveSetting, type Settings } from "../../data/settings";

export function useSettingsForm<F>(
  settings: () => Settings,
  read: (data: Settings) => F,
  onSaved: () => void
) {
  const form = ref(read(settings())) as Ref<F>;
  const saved = computed(() => JSON.stringify(read(settings())));
  const changed = computed(() => JSON.stringify(form.value) !== saved.value);
  const saving = ref(false);

  function reset() {
    form.value = read(settings());
  }
  watch(settings, (_now, before) => {
    if (JSON.stringify(form.value) === JSON.stringify(read(before))) reset();
  });

  async function save(params: Record<string, unknown>) {
    saving.value = true;
    try {
      if (await saveSetting("save_settings", params)) onSaved();
    } finally {
      saving.value = false;
    }
  }

  return { form, changed, saving, reset, save };
}

export function wholeNumber(
  text: string | number | null | undefined
): number | null {
  if (text === "" || text == null) return null;
  const value = Math.max(0, Math.floor(Number(text)));
  return Number.isFinite(value) ? value : null;
}

export function textOrNull(
  text: string | number | null | undefined
): string | null {
  const value = String(text ?? "").trim();
  return value || null;
}
