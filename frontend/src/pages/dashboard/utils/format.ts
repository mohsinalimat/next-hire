import type { Metric } from "./api";

/** Percent change from the previous period. Null when there is nothing to compare with. */
export function percentChange(
  metric: Metric | null | undefined
): number | null {
  if (!metric || metric.value == null || !metric.previous) return null;
  return Math.round(((metric.value - metric.previous) / metric.previous) * 100);
}

/** A whole percent. A share that rounds to 0 or 100 but is not reads "<1%" or ">99%",
 * so a small but real number never shows as 0%. */
export function share(part: number, total: number): string {
  if (!total || !part) return "0%";
  const percent = Math.round((part / total) * 100);
  if (percent === 0) return "<1%";
  if (percent === 100 && part < total) return ">99%";
  return `${percent}%`;
}

/** An empty source or department reads as "Not set". */
export function labelOf(value: string | null | undefined): string {
  return value || "Not set";
}

export function formatDays(days: number | null | undefined): string {
  return days == null ? "—" : `${Math.round(days)} days`;
}

export function monthLabel(isoDate: string): string {
  return new Date(`${isoDate}T00:00:00`).toLocaleDateString(undefined, {
    month: "short",
    year: "numeric",
  });
}

export function dayLabel(isoDate: string): string {
  return new Date(`${isoDate}T00:00:00`).toLocaleDateString(undefined, {
    day: "numeric",
    month: "short",
  });
}

export function shortMonthLabel(isoDate: string): string {
  return new Date(`${isoDate}T00:00:00`).toLocaleDateString(undefined, {
    month: "short",
  });
}
