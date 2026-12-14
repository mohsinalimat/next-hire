export type CsvCell = string | number | null | undefined;

/** Downloads rows as a CSV file: the Analytics pages' Export. */
export function downloadCsv(filename: string, rows: CsvCell[][]) {
  const text = rows.map((row) => row.map(csvCell).join(",")).join("\n");
  // The byte order mark makes Excel read the file as UTF-8.
  saveBlob(filename, new Blob(["﻿" + text], { type: "text/csv" }));
}

function csvCell(cell: CsvCell): string {
  const text = cell == null ? "" : String(cell);
  // A spreadsheet runs text starting with = + - @ as a formula.
  const value = /^[=+\-@\t\r]/.test(text) ? `'${text}` : text;
  return /[",\r\n]/.test(value) ? `"${value.replace(/"/g, '""')}"` : value;
}

export function saveBlob(filename: string, blob: Blob) {
  const href = URL.createObjectURL(blob);
  saveLink(filename, href);
  URL.revokeObjectURL(href);
}

export function saveLink(filename: string, href: string) {
  const link = document.createElement("a");
  link.href = href;
  link.download = filename;
  link.click();
}
