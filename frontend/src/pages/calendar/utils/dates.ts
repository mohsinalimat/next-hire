import { isoDate, parseDate, siteNow } from "../../../data/format";
import type { CalendarEvent } from "./api";

export const VIEWS = ["day", "week", "month", "agenda"] as const;
export type CalendarView = typeof VIEWS[number];

export const AGENDA_DAYS = 14;

/** A real day as YYYY-MM-DD: "2026-99-99" matches the pattern but is no date. */
export function isIsoDay(value: string): boolean {
  return (
    /^\d{4}-\d{2}-\d{2}$/.test(value) && isoDate(parseDate(value)) === value
  );
}

export function addDays(iso: string, days: number): string {
  const date = parseDate(iso);
  date.setDate(date.getDate() + days);
  return isoDate(date);
}

export function weekStart(iso: string): string {
  const date = parseDate(iso);
  return addDays(iso, -((date.getDay() + 6) % 7));
}

export function viewRange(
  view: CalendarView,
  iso: string
): { from: string; to: string } {
  if (view === "day") return { from: iso, to: iso };
  if (view === "week") {
    const from = weekStart(iso);
    return { from, to: addDays(from, 6) };
  }
  if (view === "agenda")
    return { from: iso, to: addDays(iso, AGENDA_DAYS - 1) };
  // Month: whole Monday-first weeks around the month, at most six.
  const date = parseDate(iso);
  const first = isoDate(new Date(date.getFullYear(), date.getMonth(), 1));
  const last = isoDate(new Date(date.getFullYear(), date.getMonth() + 1, 0));
  const from = weekStart(first);
  return { from, to: addDays(weekStart(last), 6) };
}

/** The selected day after one step of Previous (-1) or Next (1). */
export function step(
  view: CalendarView,
  iso: string,
  direction: 1 | -1
): string {
  if (view === "day") return addDays(iso, direction);
  if (view === "week") return addDays(iso, 7 * direction);
  if (view === "agenda") return addDays(iso, AGENDA_DAYS * direction);
  const date = parseDate(iso);
  return isoDate(new Date(date.getFullYear(), date.getMonth() + direction, 1));
}

export function daysBetween(from: string, to: string): string[] {
  const days: string[] = [];
  // An invalid day never moves forward: stop rather than loop forever.
  if (!isIsoDay(from) || !isIsoDay(to)) return days;
  for (let day = from; day <= to; day = addDays(day, 1)) days.push(day);
  return days;
}

/** "10:30" as minutes from midnight. */
export function minutes(time: string): number {
  const [hours, mins] = time.split(":").map(Number);
  return hours * 60 + mins;
}

export function nowMinutes(): number {
  return siteNow().minutes;
}

/** Minutes from `date` at `time` (site time) to now on the site's clock. */
export function minutesSince(date: string, time: string): number {
  const now = siteNow();
  const days = Math.round(
    (parseDate(now.date).getTime() - parseDate(date).getTime()) / 86_400_000
  );
  return days * 1440 + now.minutes - minutes(time);
}

/** Where the event is against now: over, running or still to come. */
export function eventState(event: CalendarEvent): "past" | "now" | "future" {
  const { date: today, minutes: now } = siteNow();
  if (event.date !== today) return event.date < today ? "past" : "future";
  if (!event.from_time) return "now";
  const end = event.to_time
    ? minutes(event.to_time)
    : minutes(event.from_time) + 60;
  if (end <= now) return "past";
  return minutes(event.from_time) <= now ? "now" : "future";
}

export type PlacedEvent = {
  event: CalendarEvent;
  start: number;
  end: number;
  /** Side-by-side position among the events it overlaps. */
  column: number;
  columns: number;
};

/**
 * Lays out one day's timed events. Events that overlap share the width: each gets
 * a column, and every event in an overlapping group knows how many columns the
 * group has. An event without an end time lasts an hour.
 */
export function placeEvents(events: CalendarEvent[]): PlacedEvent[] {
  const timed = events
    .filter((event) => event.from_time)
    .map((event) => {
      const start = minutes(event.from_time as string);
      const end = event.to_time ? minutes(event.to_time) : start + 60;
      return {
        event,
        start,
        end: Math.max(end, start + 15),
        column: 0,
        columns: 1,
      };
    })
    .sort((a, b) => a.start - b.start || b.end - a.end);

  const placed: PlacedEvent[] = [];
  let group: PlacedEvent[] = [];
  let groupEnd = -1;
  const closeGroup = () => {
    const columns = Math.max(1, ...group.map((item) => item.column + 1));
    group.forEach((item) => (item.columns = columns));
    placed.push(...group);
    group = [];
  };

  for (const item of timed) {
    if (item.start >= groupEnd && group.length) closeGroup();
    const ends: number[] = [];
    for (const other of group)
      ends[other.column] = Math.max(ends[other.column] ?? 0, other.end);
    let column = 0;
    while (ends[column] !== undefined && ends[column] > item.start) column++;
    item.column = column;
    group.push(item);
    groupEnd = Math.max(groupEnd, item.end);
  }
  if (group.length) closeGroup();
  return placed;
}
