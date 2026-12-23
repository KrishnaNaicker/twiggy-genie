import { rupees } from "./money";
import type { Limits } from "./types";

const DIETS = { veg: "Veg", jain: "Jain", eggetarian: "Eggetarian" };
const PLURALS: Record<string, string> = { peanut: "peanuts", tree_nut: "tree nuts", egg: "eggs" };

/** What the user asked for in this chat, worded like the stamps it may turn into. */
export function limitMarks(limits: Limits): string[] {
  const { diet, avoid, max_total, max_dish_price, max_eta_minutes } = limits;
  return [
    diet && diet !== "nonveg" && DIETS[diet],
    ...avoid.map((allergen) => `No ${PLURALS[allergen] ?? allergen}`),
    max_total !== null && `Under ${rupees(max_total)}`,
    max_dish_price !== null && `Under ${rupees(max_dish_price)} each`,
    max_eta_minutes !== null && `${max_eta_minutes} min`,
  ].filter((mark) => typeof mark === "string");
}
