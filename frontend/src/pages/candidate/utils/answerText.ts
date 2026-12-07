// A candidate's answer is plain text, often with paragraphs, "* " bullets, "1." steps,
// "Results:" headings and links. It is read into blocks the page draws as elements:
// never as HTML, so nothing a candidate types can become markup.

/** A run of text, a link (http or https only), or the label of a "Label: value" line. */
export type Inline = { text: string; href?: string; label?: boolean };

export type AnswerBlock =
  | { kind: "paragraph"; lines: Inline[][] }
  | { kind: "heading"; text: string }
  | { kind: "list"; ordered: boolean; items: Inline[][] };

const BULLET = /^\s*[-*•●▪–]\s+(.*)$/;
const NUMBERED = /^\s*\d{1,2}[.)]\s+(.*)$/;
// A short line that ends with a colon: "Approach:", "Results:".
const HEADING = /^[^\s].{0,58}:$/;
// Ends with a letter, digit or slash, so a full stop or comma after a link stays text.
const LINK = /https?:\/\/[^\s<>"']*[\w/#=&%~-]/gi;
const HAS_LINK = /https?:\/\//i;
// "Industry: MedTech": a short label, then the value on the same line.
const LABELLED = /^([A-Z][\w &/()'-]{1,30}):\s+(\S.*)$/;

/** The answer's text with its links. */
export function inlines(text: string): Inline[] {
  const parts: Inline[] = [];
  let last = 0;
  for (const match of text.matchAll(LINK)) {
    const at = match.index ?? 0;
    if (at > last) parts.push({ text: text.slice(last, at) });
    parts.push({ text: match[0], href: match[0] });
    last = at + match[0].length;
  }
  if (last < text.length) parts.push({ text: text.slice(last) });
  return parts;
}

/** One line's inlines; a "Label: value" line keeps its label apart. */
function lineInlines(line: string): Inline[] {
  const labelled = HAS_LINK.test(line.split(":")[0])
    ? null
    : line.match(LABELLED);
  if (!labelled) return inlines(line);
  return [
    { text: `${labelled[1]}:`, label: true },
    { text: " " },
    ...inlines(labelled[2]),
  ];
}

/** The blocks of an answer: paragraphs (split on blank lines), lists and headings. */
export function answerBlocks(answer: string): AnswerBlock[] {
  const blocks: AnswerBlock[] = [];
  let paragraph: Inline[][] | null = null;
  let list: Extract<AnswerBlock, { kind: "list" }> | null = null;
  const close = () => {
    paragraph = null;
    list = null;
  };
  for (const raw of answer.replace(/\r\n?/g, "\n").split("\n")) {
    const line = raw.trim();
    if (!line) {
      close();
      continue;
    }
    const bullet = line.match(BULLET);
    const numbered = bullet ? null : line.match(NUMBERED);
    const item = bullet ?? numbered;
    if (item) {
      const ordered = Boolean(numbered);
      if (!list || list.ordered !== ordered) {
        list = { kind: "list", ordered, items: [] };
        blocks.push(list);
        paragraph = null;
      }
      list.items.push(lineInlines(item[1]));
      continue;
    }
    if (HEADING.test(line) && !HAS_LINK.test(line)) {
      blocks.push({ kind: "heading", text: line.slice(0, -1) });
      close();
      continue;
    }
    list = null;
    if (!paragraph) {
      paragraph = [];
      blocks.push({ kind: "paragraph", lines: paragraph });
    }
    paragraph.push(lineInlines(line));
  }
  return blocks;
}
