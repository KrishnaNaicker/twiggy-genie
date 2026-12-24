import { rupees } from "./money";
import type { Limits, Profile } from "./types";
import { ENGLISH, type Words } from "./words";

const PLURALS: Record<string, string> = { peanut: "peanuts", tree_nut: "tree nuts", egg: "eggs" };

/** What the user asked for in this chat, worded like the stamps it may turn into. */
export function limitMarks(limits: Limits, words: Words): string[] {
  const { diet, avoid, max_total, max_dish_price, max_eta_minutes } = limits;
  return [
    diet && diet !== "nonveg" && words.diets[diet],
    // "Bina peanut" needs no plural.
    ...avoid.map((allergen) =>
      words.noAllergen(words === ENGLISH ? nameAllergen(allergen) : allergen.replace("_", " ")),
    ),
    max_total !== null && words.under(rupees(max_total)),
    max_dish_price !== null && words.underEach(rupees(max_dish_price)),
    max_eta_minutes !== null && `${max_eta_minutes} min`,
  ].filter((mark) => typeof mark === "string");
}

/** The profile Genie works with, such as "Delivering to Delhi. Veg, no peanuts or sesame." */
export function describeProfile({ city, diet, allergens }: Profile): string {
  const without = allergens.length ? `, no ${joinWords(allergens.map(nameAllergen), "or")}` : "";
  return `Delivering to ${city}. ${ENGLISH.diets[diet]}${without}.`;
}

const nameAllergen = (allergen: string) => PLURALS[allergen] ?? allergen;

export function joinWords(words: string[], last: string): string {
  const final = words.at(-1) ?? "";
  return words.length > 1 ? `${words.slice(0, -1).join(", ")} ${last} ${final}` : final;
}
