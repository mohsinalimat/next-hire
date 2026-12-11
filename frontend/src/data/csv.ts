import { call, toast } from "frappe-ui";
import { getCall } from "./call";
import { showError } from "./notify";

export type CsvCell = string | number | null | undefined;

/** Downloads rows as a CSV file: the Analytics pages' Export. */
export function downloadCsv(filename: string, rows: CsvCell[][]) {
  const text = rows
    .map((row) =>
      row
        .map((cell) => {
          const text = cell == null ? "" : String(cell);
          // A cell starting with = + - @ runs as a formula in a spreadsheet: keep it text.
          const value = /^[=+\-@\t\r]/.test(text) ? `'${text}` : text;
          return /[",\r\n]/.test(value)
            ? `"${value.replace(/"/g, '""')}"`
            : value;
        })
        .join(",")
    )
    .join("\n");
  // The byte order mark makes Excel read the file as UTF-8 (names with accents, ₹).
  saveBlob(filename, new Blob(["\ufeff" + text], { type: "text/csv" }));
}

function saveBlob(filename: string, blob: Blob) {
  const href = URL.createObjectURL(blob);
  saveLink(filename, href);
  URL.revokeObjectURL(href);
}

function saveLink(filename: string, href: string) {
  const link = document.createElement("a");
  link.href = href;
  link.download = filename;
  link.click();
}

const EXPORTS = "next_hire.api.exports.";
// A long list is written by a background job: the page asks every POLL_MS whether its
// file is ready, for up to MAX_WAIT_MS. Export again later gets the same file.
const POLL_MS = 3000;
const MAX_WAIT_MS = 10 * 60 * 1000;

export type ExportList = "candidates" | "jobs";
export type ExportFormat = "csv" | "xlsx";
/** A column of the exported file, and the page column it belongs to ("record" for the
 * record's own fields). */
export type ExportField = { key: string; label: string; column: string };
export type ExportFields = { doctype: string; fields: ExportField[] };
export const GET_EXPORT_FIELDS = EXPORTS + "get_export_fields";

type ExportAnswer = {
  id?: string;
  status: "ready" | "running" | "failed" | "missing";
  /** The CSV text of a short list. */
  csv?: string;
  /** The Excel file of a short list, in base64. */
  content?: string;
  content_type?: string;
  file_url?: string;
  file_name?: string;
  rows?: number;
  truncated?: boolean;
  made_at?: string;
  error?: string;
};

/**
 * Exports a list (`next_hire/api/exports.py` writes the file): `params` are the list's
 * filters and sort, as the list sends them, and `fields` the picked fields in order.
 * A short list downloads at once. A long one is written in the background:
 * `onBackground` runs, the page asks until the file is ready and downloads it, and
 * Notifications get an entry that opens it again. Throws when the export fails.
 */
export async function exportList(
  list: ExportList,
  params: Record<string, unknown>,
  fields: string[],
  format: ExportFormat,
  onBackground: () => void
) {
  let answer = await call<ExportAnswer>(EXPORTS + "export_list", {
    list_name: list,
    params: JSON.stringify(params),
    fields: JSON.stringify(fields),
    file_format: format,
    // The notification of a background export opens this page again.
    page: window.location.pathname + window.location.search,
  });
  if (answer.status === "running") {
    onBackground();
    toast.info(
      "This list is long, so the export is prepared in the background. It downloads when ready, and Notifications tell you too."
    );
    answer = await waitForExport(answer.id!);
  }
  save(answer);
}

async function waitForExport(id: string): Promise<ExportAnswer> {
  const until = Date.now() + MAX_WAIT_MS;
  for (;;) {
    await new Promise((resolve) => window.setTimeout(resolve, POLL_MS));
    const answer = await getCall<ExportAnswer>(EXPORTS + "get_export", {
      export_id: id,
    });
    if (answer.status !== "running") return answer;
    if (Date.now() > until)
      throw new Error(
        "The export is still running. Click Export again in a few minutes to download it."
      );
  }
}

function save(answer: ExportAnswer) {
  if (answer.status === "failed" || answer.status === "missing")
    throw new Error(answer.error || "The export failed. Try again.");
  if (answer.csv != null)
    saveBlob(answer.file_name!, new Blob([answer.csv], { type: "text/csv" }));
  else if (answer.content != null)
    saveBlob(
      answer.file_name!,
      new Blob(
        [Uint8Array.from(atob(answer.content), (c) => c.charCodeAt(0))],
        {
          type: answer.content_type,
        }
      )
    );
  else saveLink(answer.file_name!, answer.file_url!);
  if (answer.truncated)
    toast.warning(
      `Exported the first ${answer.rows?.toLocaleString()} rows. Narrow the filters to export the rest.`
    );
}

/**
 * Downloads a kept export from its notification's link (`?export=<id>`), waiting for it
 * when it still runs. An export past its 2 hours is gone: the toast says to export again.
 */
export async function openKeptExport(id: string) {
  try {
    let answer = await getCall<ExportAnswer>(EXPORTS + "get_export", {
      export_id: id,
    });
    if (answer.status === "running") answer = await waitForExport(id);
    if (answer.status === "missing") {
      toast.warning(
        "This export is no longer kept. Click Export to make it again."
      );
      return;
    }
    save(answer);
  } catch (error) {
    showError(error, "Could not download the export");
  }
}
