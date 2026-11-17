/** Series colors from the design board. All are frappe-ui tokens, so they follow dark mode. */
export const SERIES_COLORS = [
  "var(--chart-categorical-1)",
  "var(--surface-orange-6)",
  "var(--chart-categorical-3)",
  "var(--chart-categorical-5)",
  "var(--surface-teal-7)",
  "var(--chart-categorical-7)",
  "var(--surface-pink-7)",
  "var(--chart-categorical-6)",
  "var(--chart-categorical-2)",
];
/** "Not set" and "Others" are gray, so they never look like a real category. */
export const OTHER_COLOR = "var(--ink-gray-4)";

export function seriesColor(index: number, value?: string | null): string {
  return value ? SERIES_COLORS[index % SERIES_COLORS.length] : OTHER_COLOR;
}

/** Axis ticks from 0 to a round maximum over the data, in `steps` equal parts.
 * The dashboard counts people and days, so a step is never less than 1. */
export function niceTicks(max: number, steps = 5): number[] {
  const raw = Math.max(max, 1) / steps;
  const magnitude = 10 ** Math.floor(Math.log10(raw));
  const nice =
    [1, 2, 2.5, 5, 10].map((m) => m * magnitude).find((s) => s >= raw) ?? raw;
  const step = Math.max(1, Math.ceil(nice));
  return Array.from({ length: steps + 1 }, (_, i) => step * i);
}
