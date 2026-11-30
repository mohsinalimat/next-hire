import { readonly, ref, type Ref } from "vue";

/**
 * Whether the window is narrower than a Tailwind breakpoint. One shared listener
 * per query, so any number of components can read it.
 */
function below(px: number): Readonly<Ref<boolean>> {
  const query = window.matchMedia(`(max-width: ${px - 0.02}px)`);
  const matches = ref(query.matches);
  query.addEventListener("change", (event) => (matches.value = event.matches));
  return readonly(matches);
}

export const isPhone = below(640);
export const isNarrow = below(1024);

/** On a phone the sidebar is a drawer over the page, opened from the header's menu button. */
export const navOpen = ref(false);
