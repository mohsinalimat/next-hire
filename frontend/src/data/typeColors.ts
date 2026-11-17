// Interview Types are per site, so each one gets a hue from its name. One type keeps
// one color on Home and on the Calendar. The class names are written out in full
// so Tailwind keeps them.

export type TypeColor = {
  /** The thin bar beside an interview row or event. */
  bar: string;
  /** The event block and badge: a light background with dark text. */
  tint: string;
  /**
   * A ticked checkbox in the type filter: the board's fill, with a white check in
   * both themes, as frappe-ui's Checkbox draws its tick (`text-ink-base` turns dark
   * in dark mode).
   */
  box: string;
};

const TYPE_COLORS: TypeColor[] = [
  {
    bar: "bg-surface-cyan-7",
    tint: "bg-surface-cyan-2 text-ink-cyan-8",
    box: "bg-surface-cyan-6 text-white",
  },
  {
    bar: "bg-surface-amber-6",
    tint: "bg-surface-amber-2 text-ink-amber-8",
    box: "bg-surface-amber-6 text-white",
  },
  {
    bar: "bg-surface-red-7",
    tint: "bg-surface-red-2 text-ink-red-8",
    box: "bg-surface-red-6 text-white",
  },
  {
    bar: "bg-surface-violet-6",
    tint: "bg-surface-violet-2 text-ink-violet-8",
    box: "bg-surface-violet-6 text-white",
  },
  {
    bar: "bg-surface-green-7",
    tint: "bg-surface-green-2 text-ink-green-8",
    box: "bg-surface-green-6 text-white",
  },
  {
    bar: "bg-surface-blue-7",
    tint: "bg-surface-blue-2 text-ink-blue-8",
    box: "bg-surface-blue-6 text-white",
  },
];

export function typeColor(type: string | null): TypeColor {
  let hash = 0;
  for (const char of type ?? "") hash = (hash * 31 + char.charCodeAt(0)) >>> 0;
  return TYPE_COLORS[hash % TYPE_COLORS.length];
}
