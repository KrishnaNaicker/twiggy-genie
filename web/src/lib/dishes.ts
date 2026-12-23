// Finds dishes with their prices in Genie's lists, so that a list can be laid out like a menu.

import { lineText, type Line } from "./markdown";

/** A dish on one row: its name, its price at the end, and anything else said about it. */
export type DishRow = { name: Line; price: string; details: Line };

export type Entry =
  | { kind: "dish"; dish: DishRow }
  /** A restaurant, with what is said about it or the dishes that follow on the same line. */
  | { kind: "place"; name: Line; rest: Line; dishes: DishRow[] }
  | { kind: "words" };

const PRICE = /₹\s?\d+(?:,\d+)*(?:\.\d+)?/g;
const PRICE_THEN_COMMA = /₹\s?\d+(?:,\d+)*\)?[,;]\s+/g;
const SEPARATOR = /[\s,;:|·–—-]/;
// "A dosa for ₹200" is a sentence, and cutting it would leave "A dosa for".
const LEADS_ON =
  /\b(?:a|about|above|and|around|at|below|costs?|for|from|is|just|of|only|or|over|than|to|total|under|within)$/i;

export function readEntry(line: Line): Entry {
  const text = lineText(line);
  const first = line[0];
  const afterName = first?.bold ? text.slice(first.text.length) : "";
  const said = /^\s*[:–—-]\s*(?=\S)/.exec(afterName);
  // Not "**Dosa** – ₹200", where the bold words are the dish itself.
  if (first && said && /^[^₹]*\p{L}[^₹]*₹/u.test(afterName)) {
    const rest = cut(line, first.text.length + said[0].length);
    const dishes = splitDishes(rest);
    return { kind: "place", name: [first], rest: dishes.length ? [] : rest, dishes };
  }
  const dish = readDish(line);
  return dish ? { kind: "dish", dish } : { kind: "words" };
}

function readDish(line: Line): DishRow | null {
  const text = lineText(line);
  const prices = [...text.matchAll(PRICE)];
  const [price] = prices;
  if (!price || prices.length > 1) return null;

  let nameEnd = price.index;
  const inBrackets = /\(\s*$/.test(text.slice(0, nameEnd));
  if (inBrackets) nameEnd = text.lastIndexOf("(", nameEnd);
  while (nameEnd > 0 && SEPARATOR.test(text[nameEnd - 1]!)) nameEnd--;
  const name = text.slice(0, nameEnd);
  if (!/\p{L}/u.test(name) || LEADS_ON.test(name)) return null;

  const after = text.slice(price.index + price[0].length);
  const gap = /^\s*(?:[),.;·|–—-]\s*)*/.exec(after)![0];
  const more = after.slice(gap.length);
  // Words that run straight on, as in "₹200 each day", belong to a sentence.
  if (more && !gap.trim() && !more.startsWith("(")) return null;
  return {
    name: cut(line, 0, nameEnd),
    price: price[0].replace(/\s/g, ""),
    details: cut(line, text.length - more.length),
  };
}

/** Read "Paneer Biryani ₹204, Veg Biryani ₹180" as two dishes, or as none if any part isn't one. */
function splitDishes(line: Line): DishRow[] {
  const text = lineText(line);
  const ends = [...text.matchAll(PRICE_THEN_COMMA)].map((end) => end.index + end[0].length);
  const dishes = [0, ...ends].map((from, index) => readDish(cut(line, from, ends[index])));
  return dishes.every((dish) => dish !== null) ? dishes : [];
}

/** Take a part of a line and keep its bold and italics. */
function cut(line: Line, from: number, to = Infinity): Line {
  const parts: Line = [];
  let at = 0;
  for (const span of line) {
    const text = span.text.slice(Math.max(0, from - at), Math.max(0, to - at));
    if (text) parts.push({ ...span, text });
    at += span.text.length;
  }
  return parts;
}
