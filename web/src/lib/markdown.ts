// Reads the little formatting Genie uses: bold, italics, headings and lists. Everything else,
// links, images and HTML included, stays the text it is.

export type Span = { text: string; bold: boolean; italic: boolean };
export type Line = Span[];
export type Item = { lines: Line[]; children: Block[] };
export type Block =
  | { kind: "text"; heading: boolean; lines: Line[] }
  | { kind: "list"; ordered: boolean; start: number; items: Item[] };

type List = Extract<Block, { kind: "list" }>;

const HEADING = /^ {0,3}#{1,6}\s+(.*?)\s*#*$/;
const RULE = /^ {0,3}([-*_])(\s*\1){2,}\s*$/;
const LIST_ITEM = /^(\s*)(?:([-*+•])|(\d{1,3})[.)])\s+(.*)$/;
// While a reply is being written, its last line may be the start of a list, a heading or bold.
const MAYBE_A_MARKER = /^\s*(?:[-+•]|[*_]{1,3}|#{1,6}|\d{1,3}[.)]?)\s*$/;

/** Read a reply. While it is still being written, hold back signs that don't mean anything yet. */
export function readMarkdown(text: string, unfinished = false): Block[] {
  const lines = text.replace(/\r\n?/g, "\n").split("\n");
  if (unfinished && MAYBE_A_MARKER.test(lines.at(-1) ?? "")) lines.pop();

  const blocks: Block[] = [];
  // The lists that are open now, from the outermost to the innermost.
  let open: { list: List; indent: number }[] = [];
  let afterBlank = true;

  lines.forEach((line, index) => {
    if (!line.trim() || RULE.test(line)) {
      afterBlank = true;
      return;
    }
    const read = (part: string) => readLine(part, unfinished && index === lines.length - 1);

    const found = LIST_ITEM.exec(line);
    if (found) {
      const [, space = "", bullet, number, rest = ""] = found;
      const indent = space.replaceAll("\t", "    ").length;
      const item: Item = { lines: [read(rest)], children: [] };
      open = findList(open, blocks, { indent, ordered: !bullet, start: Number(number ?? 1) });
      open.at(-1)!.list.items.push(item);
      afterBlank = false;
      return;
    }

    const heading = HEADING.exec(line);
    const current = open.at(-1)?.list.items.at(-1);
    if (current && !heading && /^\s/.test(line)) {
      current.lines.push(read(line.trim()));
      afterBlank = false;
      return;
    }

    open = [];
    const previous = blocks.at(-1);
    if (heading) {
      blocks.push({ kind: "text", heading: true, lines: [read(heading[1] ?? "")] });
    } else if (!afterBlank && previous?.kind === "text" && !previous.heading) {
      previous.lines.push(read(line.trim()));
    } else {
      blocks.push({ kind: "text", heading: false, lines: [read(line.trim())] });
    }
    afterBlank = false;
  });
  return blocks;
}

/** Find the list a new item belongs to, or start one in the right place. */
function findList(
  open: { list: List; indent: number }[],
  blocks: Block[],
  item: { indent: number; ordered: boolean; start: number },
): { list: List; indent: number }[] {
  const { indent, ordered, start } = item;
  const fits = open.findLastIndex(
    ({ list, indent: other }) => other <= indent + 1 && indent <= other + 1 && list.ordered === ordered,
  );
  if (fits >= 0) return open.slice(0, fits + 1);

  // Dishes are often written right under a numbered restaurant, without any indentation.
  const parent = open.findLast(
    ({ list, indent: other }) => other < indent - 1 || (other <= indent && list.ordered && !ordered),
  );
  const list: List = { kind: "list", ordered, start, items: [] };
  (parent?.list.items.at(-1)?.children ?? blocks).push(list);
  const outer = parent ? open.slice(0, open.indexOf(parent) + 1) : [];
  return [...outer, { list, indent }];
}

/** Split a line where bold or italics begin and end. Signs that are never closed are left out. */
function readLine(text: string, unfinished: boolean): Line {
  const spans: Line = [];
  let bold = false;
  let italic = false;
  let words = "";

  const flush = () => {
    if (words) spans.push({ text: words, bold, italic });
    words = "";
  };

  for (let at = 0; at < text.length; at++) {
    const sign = text[at]!;
    const next = text[at + 1];
    if (sign === "\\" && next && /[\\*_#[\]()`.+-]/.test(next)) {
      words += next;
      at++;
      continue;
    }
    if (sign !== "*" && sign !== "_") {
      words += sign;
      continue;
    }

    const before = text[at - 1] ?? " ";
    const double = next === sign;
    const after = text[at + (double ? 2 : 1)] ?? " ";
    // An underscore inside a word, as in add_to_cart, is part of the word.
    const canOpen = !/\s/.test(after) && (sign === "*" || !/\w/.test(before));
    const canClose = !/\s/.test(before) && (sign === "*" || !/\w/.test(after));
    const isLast = at + (double ? 2 : 1) >= text.length;

    if (double) {
      if (bold ? canClose : canOpen) {
        flush();
        bold = !bold;
      } else if (!(unfinished && isLast) && !bold && sign === "_") {
        words += "__";
      }
      at++;
    } else if (italic ? canClose : canOpen) {
      flush();
      italic = !italic;
    } else if (!(unfinished && isLast) && !(bold && isLast)) {
      words += sign;
    }
  }
  flush();
  return spans;
}

export const lineText = (line: Line) => line.map((span) => span.text).join("");

/** The words alone, for a screen reader. */
export function plainText(blocks: Block[]): string {
  return blocks
    .flatMap((block) =>
      block.kind === "text"
        ? block.lines.map(lineText)
        : block.items.flatMap((item) => [
            ...item.lines.map(lineText),
            ...(item.children.length ? [plainText(item.children)] : []),
          ]),
    )
    .join("\n");
}
