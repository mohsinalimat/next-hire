// Date and time labels shared by Home, Jobs and Candidates. Frappe sends dates as
// "YYYY-MM-DD" and datetimes as "YYYY-MM-DD HH:MM:SS.ffffff", in the site time zone.

const DAY_MS = 24 * 60 * 60 * 1000;

export function parseDate(value: string): Date {
  return new Date(
    value.length <= 10 ? `${value}T00:00:00` : value.replace(" ", "T")
  );
}

export function isoDate(date: Date): string {
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${date.getFullYear()}-${month}-${day}`;
}

/** Whole days from the date to today. Negative for a future date. */
export function daysAgo(value: string): number {
  const start = parseDate(value.slice(0, 10)).getTime();
  const today = parseDate(isoDate(new Date())).getTime();
  return Math.round((today - start) / DAY_MS);
}

/** "Oct 5", with the year when it is not this year. */
export function shortDate(value: string | null | undefined): string {
  if (!value) return "—";
  const date = parseDate(value);
  return date.toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year:
      date.getFullYear() === new Date().getFullYear() ? undefined : "numeric",
  });
}

/** "Fri, Oct 9". */
export function weekdayDate(value: string): string {
  return parseDate(value).toLocaleDateString(undefined, {
    weekday: "short",
    month: "short",
    day: "numeric",
  });
}

/** "Mon, 05 Oct 2026". */
export function longDate(value: string): string {
  return parseDate(value).toLocaleDateString(undefined, {
    weekday: "short",
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

/** "10:00 AM" from "10:00". */
export function timeLabel(value: string): string {
  const [hours, minutes] = value.split(":").map(Number);
  const date = new Date();
  date.setHours(hours, minutes, 0, 0);
  return date.toLocaleTimeString(undefined, {
    hour: "numeric",
    minute: "2-digit",
  });
}

export function timeRange(from: string | null, to: string | null): string {
  if (!from) return "";
  return to ? `${timeLabel(from)} – ${timeLabel(to)}` : timeLabel(from);
}

/** "2h ago", "Today", "Yesterday", or the date. */
export function relativeTime(value: string | null | undefined): string {
  if (!value) return "—";
  const date = parseDate(value);
  const minutes = Math.round((Date.now() - date.getTime()) / 60000);
  if (value.length > 10 && minutes >= 0 && minutes < 60)
    return minutes <= 1 ? "Just now" : `${minutes}m ago`;
  if (value.length > 10 && minutes >= 0 && minutes < 12 * 60)
    return `${Math.round(minutes / 60)}h ago`;
  const days = daysAgo(value);
  if (days === 0) return "Today";
  if (days === 1) return "Yesterday";
  return shortDate(value);
}

export function plural(count: number, one: string, many = `${one}s`): string {
  return `${count} ${count === 1 ? one : many}`;
}
