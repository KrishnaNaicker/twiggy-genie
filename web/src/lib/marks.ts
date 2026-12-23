import { rupees } from "./money";
import type { Limits, Profile } from "./types";

const DIETS = { veg: "Veg", jain: "Jain", eggetarian: "Eggetarian", nonveg: "Non-veg" };
const PLURALS: Record<string, string> = { peanut: "peanuts", tree_nut: "tree nuts", egg: "eggs" };

/** What the user asked for in this chat, worded like the stamps it may turn into. */
export function limitMarks(limits: Limits): string[] {
  const { diet, avoid, max_total, max_dish_price, max_eta_minutes } = limits;
  return [
    diet && diet !== "nonveg" && DIETS[diet],
    ...avoid.map((allergen) => `No ${nameAllergen(allergen)}`),
    max_total !== null && `Under ${rupees(max_total)}`,
    max_dish_price !== null && `Under ${rupees(max_dish_price)} each`,
    max_eta_minutes !== null && `${max_eta_minutes} min`,
  ].filter((mark) => typeof mark === "string");
}

/** The profile Genie works with, such as "Delivering to Delhi. Veg, no peanuts or sesame." */
export function describeProfile({ city, diet, allergens }: Profile): string {
  const without = allergens.length ? `, no ${joinWords(allergens.map(nameAllergen), "or")}` : "";
  return `Delivering to ${city}. ${DIETS[diet]}${without}.`;
}

const nameAllergen = (allergen: string) => PLURALS[allergen] ?? allergen;

export function joinWords(words: string[], last: "and" | "or"): string {
  const final = words.at(-1) ?? "";
  return words.length > 1 ? `${words.slice(0, -1).join(", ")} ${last} ${final}` : final;
}
