import { readFileSync } from "node:fs";

import { expect, test } from "@playwright/test";

import { readEntry, type DishRow } from "../src/lib/dishes";
import { lineText, plainText, readMarkdown, type Block, type Line } from "../src/lib/markdown";

const LISTS = `I found **two** places:

1. **Royal Point 3** (rated 4.6)
   - Paneer Biryani: ₹204
   - *Veg* Biryani - ₹2,720
2. **Chaat Corner 45**
* Pav Bhaji ₹136

Which one sounds good?
Or something **else**?`;

/** Show blocks in one short string, so that a test reads like the page. */
function sketch(blocks: Block[]): string {
  return blocks
    .map((block) => {
      if (block.kind === "text") return block.lines.map(sketchLine).join(" / ");
      const items = block.items.map((item) =>
        [item.lines.map(sketchLine).join(" / "), sketch(item.children)].filter(Boolean).join(" "),
      );
      return `${block.ordered ? `ol${block.start}` : "ul"}(${items.join("; ")})`;
    })
    .join(" | ");
}
const sketchLine = (line: Line) =>
  line
    .map(({ text, bold, italic }) => `${bold ? "<b>" : ""}${italic ? "<i>" : ""}${text}`)
    .join("<>");

test("bold, lists and line breaks are read", () => {
  expect(sketch(readMarkdown(LISTS))).toBe(
    "I found <><b>two<> places: | " +
      "ol1(<b>Royal Point 3<> (rated 4.6) ul(Paneer Biryani: ₹204; <i>Veg<> Biryani - ₹2,720); " +
      "<b>Chaat Corner 45 ul(Pav Bhaji ₹136)) | " +
      "Which one sounds good? / Or something <><b>else<>?",
  );
});

test("the form that Genie's prompt asks for becomes a row with a price", () => {
  const prompt = readFileSync(new URL("../../backend/app/agent/prompt.py", import.meta.url), "utf8");
  const example = /^- \*\*.*$/m.exec(prompt)![0];
  expect(entry(example.slice(2))).toBe("Chilli Paneer|₹184|Royal Point 3, restaurant rated 4.2");
});

test("no sign of formatting shows at any moment of a reply", () => {
  const samples = [
    LISTS,
    "**Royal Point 3**\n- **Paneer Biryani** – ₹204\n- __Raita__ – ₹40",
    "***Both*** and _this_ too\n\n## Dishes\n* one\n* two\n  * three",
    "1) **A**\n\n2) **B**: x",
  ];
  for (const text of samples) {
    for (let length = 1; length <= text.length; length++) {
      const shown = plainText(readMarkdown(text.slice(0, length), true));
      expect(shown, `after ${JSON.stringify(text.slice(0, length))}`).not.toMatch(/[*#]|__|^[-•]/m);
    }
    expect(plainText(readMarkdown(text))).not.toMatch(/[*#]|__/);
  }
});

test("words never disappear while a reply grows", () => {
  let before = "";
  for (let length = 1; length <= LISTS.length; length++) {
    const letters = plainText(readMarkdown(LISTS.slice(0, length), true)).replace(/[^\p{L}₹]/gu, "");
    expect(letters.startsWith(before)).toBe(true);
    before = letters;
  }
});

for (const [text, shown] of [
  ["A 5* place, 2 * 3 is 6", "A 5* place, 2 * 3 is 6"],
  ["add_to_cart and snake_case", "add_to_cart and snake_case"],
  ["[menu](https://evil.example) ![x](https://evil.example/a.png)", null],
  ["<b>hi</b> <img src=x onerror=alert(1)>", null],
  ["Never **closed", "Never closed"],
  ["Closed **late **", "Closed late "],
  [String.raw`\*not bold\*`, "*not bold*"],
  ["₹272, about 22 min - quick!", null],
  ["1 Pav Bhaji (Regular) from Chaat Corner 45.", null],
] as const) {
  test(`plain text stays as it is: ${text.slice(0, 30)}`, () => {
    expect(plainText(readMarkdown(text))).toBe(shown ?? text);
  });
}

const entry = (text: string) => {
  const [block] = readMarkdown(`- ${text}`);
  if (block?.kind !== "list") throw new Error("not a list");
  const read = readEntry(block.items[0]!.lines[0]!);
  const dish = (row: DishRow) =>
    [lineText(row.name), row.price, lineText(row.details)].filter(Boolean).join("|");
  if (read.kind === "dish") return dish(read.dish);
  if (read.kind === "place") {
    return `${lineText(read.name)} > ${read.dishes.map(dish).join(" + ") || lineText(read.rest)}`;
  }
  return "words";
};

for (const [text, read] of [
  ["Paneer Biryani: ₹204", "Paneer Biryani|₹204"],
  ["Paneer Biryani (Large) – ₹2,720.", "Paneer Biryani (Large)|₹2,720"],
  ["Paneer Biryani (₹204)", "Paneer Biryani|₹204"],
  ["**Paneer Biryani** - ₹204", "Paneer Biryani|₹204"],
  ["Paneer Biryani, ₹204, spice 3 of 5", "Paneer Biryani|₹204|spice 3 of 5"],
  ["Paneer Biryani ₹204 (spice 3)", "Paneer Biryani|₹204|(spice 3)"],
  ["**Royal Point 3** – Paneer Biryani ₹204, Raita ₹40", "Royal Point 3 > Paneer Biryani|₹204 + Raita|₹40"],
  ["**Royal Point 3**: Paneer Biryani for ₹204 or so", "Royal Point 3 > Paneer Biryani for ₹204 or so"],
  ["**Royal Point 3**: Thali ₹2,720, Raita ₹40, Naan ₹30", "Royal Point 3 > Thali|₹2,720 + Raita|₹40 + Naan|₹30"],
  ["**Royal Point 3** (rated 4.6)", "words"],
  ["A dosa for ₹200", "words"],
  ["Anything under ₹300 is fine", "words"],
  ["Between ₹200 and ₹300", "words"],
] as const) {
  test(`a list entry is read right: ${text}`, () => {
    expect(entry(text)).toBe(read);
  });
}
