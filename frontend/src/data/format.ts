// Date and time labels shared by Home, Jobs and Candidates. Frappe sends dates as
// "YYYY-MM-DD" and datetimes as "YYYY-MM-DD HH:MM:SS.ffffff", in the site time zone.

import { boot } from "./boot";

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

/**
 * Today and the minutes since midnight on the site's clock. Interview dates and times
 * are in the site's time zone, so a browser in another zone compares against this,
 * not its own clock.
 */
export function siteNow(): { date: string; minutes: number } {
  let parts: Intl.DateTimeFormatPart[];
  try {
    parts = new Intl.DateTimeFormat("en-CA", {
      timeZone: boot.timeZone,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hourCycle: "h23",
    }).formatToParts(new Date());
  } catch {
    // An unknown zone: fall back to the browser's clock.
    const now = new Date();
    return {
      date: isoDate(now),
      minutes: now.getHours() * 60 + now.getMinutes(),
    };
  }
  const part = (type: string) =>
    parts.find((item) => item.type === type)?.value ?? "0";
  return {
    date: `${part("year")}-${part("month")}-${part("day")}`,
    minutes: Number(part("hour")) * 60 + Number(part("minute")),
  };
}

export function siteToday(): string {
  return siteNow().date;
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

/** A Desk Duration (seconds) as "45 min", "1 h" or "1 h 30 min". */
export function durationLabel(seconds: number): string {
  const minutes = Math.round(seconds / 60);
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  if (!hours) return `${rest} min`;
  return rest ? `${hours} h ${rest} min` : `${hours} h`;
}

/** Plain text as HTML for a comment or an email: escaped, with line breaks kept. */
export function textToHtml(text: string): string {
  const escaped = text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
  return escaped
    .split(/\n{2,}/)
    .map((paragraph) => `<p>${paragraph.replace(/\n/g, "<br>")}</p>`)
    .join("");
}

/**
 * A whole number grouped as a Frappe number format writes it (`Currency.number_format`
 * or the site's): "#,##,###.##" groups by lakhs (1,20,000), "#.###,##" uses dots
 * (120.000), "# ###.##" spaces. Decimals are dropped: salaries show whole amounts.
 */
export function formatNumber(value: number, format = "#,###.##"): string {
  const indian = format.startsWith("#,##,###");
  // The group separator is what follows the first "#" ("," "." " " "'" or ", ").
  const separator = /^#([^#]+)#/.exec(format)?.[1] ?? ",";
  const digits = String(Math.round(Math.abs(value)));
  const groups: string[] = [];
  let rest = digits;
  if (indian && rest.length > 3) {
    groups.unshift(rest.slice(-3));
    rest = rest.slice(0, -3);
    while (rest.length > 2) {
      groups.unshift(rest.slice(-2));
      rest = rest.slice(0, -2);
    }
  } else {
    while (rest.length > 3) {
      groups.unshift(rest.slice(-3));
      rest = rest.slice(0, -3);
    }
  }
  if (rest) groups.unshift(rest);
  return `${value < 0 ? "-" : ""}${groups.join(separator)}`;
}
