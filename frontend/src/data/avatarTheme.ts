// A person's avatar without a photo gets a color from their name, so one person keeps
// one color on every page. Gray stays for avatars that pass it on purpose (someone who
// has not answered yet). frappe-ui's Avatar draws each theme in both color modes.

export type AvatarTheme =
  | "gray"
  | "blue"
  | "green"
  | "amber"
  | "red"
  | "violet";

const THEMES: AvatarTheme[] = ["blue", "green", "amber", "violet", "red"];

export function avatarTheme(name: string | null | undefined): AvatarTheme {
  const key = (name ?? "").trim().toLowerCase();
  if (!key) return "gray";
  let hash = 0;
  for (const char of key) hash = (hash * 31 + char.charCodeAt(0)) >>> 0;
  return THEMES[hash % THEMES.length];
}

// The hues busy times can take: the avatar themes first, then more from the design
// tokens, so a panel of up to 10 people never shares a color.
const BUSY_HUES = [...THEMES, "cyan", "pink", "orange", "teal", "purple"];

/**
 * The hue of each person's busy times on the calendar, in panel order. Each starts from
 * their avatar's color; when someone earlier has it, the next free hue. The same panel
 * always gets the same colors.
 */
export function busyHues(names: string[]): string[] {
  const taken = new Set<string>();
  return names.map((name) => {
    const own = avatarTheme(name);
    const hue =
      !taken.has(own) || taken.size >= BUSY_HUES.length
        ? own
        : BUSY_HUES.find((item) => !taken.has(item)) ?? own;
    taken.add(hue);
    return hue;
  });
}

/** A hue's busy-time colors: `stripe` fills the band, `edge` marks its left side. */
export function busyColors(hue: string): { stripe: string; edge: string } {
  return hue === "gray"
    ? { stripe: "var(--surface-gray-4)", edge: "var(--surface-gray-6)" }
    : { stripe: `var(--surface-${hue}-3)`, edge: `var(--surface-${hue}-6)` };
}
