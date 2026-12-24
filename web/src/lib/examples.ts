import type { Profile } from "./types";

export type Meal = "breakfast" | "lunch" | "snack" | "dinner" | "night";

/** The hour in India, wherever the user's clock is. */
export function indianHour(now = new Date()): number {
  const hour = now.toLocaleTimeString("en-GB", { hour: "2-digit", timeZone: "Asia/Kolkata" });
  return Number(hour.slice(0, 2));
}

export function mealAt(hour: number): Meal {
  if (hour < 5 || hour >= 23) return "night";
  if (hour < 11) return "breakfast";
  if (hour < 16) return "lunch";
  return hour < 19 ? "snack" : "dinner";
}

/**
 * What to try in a new chat: one for the message box, and two to press. Each has to have a real
 * answer in the user's city, for their diet and allergies, which e2e/examples.spec.ts checks
 * against the menus.
 */
export function pickExamples(
  { city, diet, allergens }: Pick<Profile, "city" | "diet" | "allergens">,
  meal: Meal,
) {
  const avoids = (...both: string[]) => both.every((allergen) => allergens.includes(allergen));
  const hasDesserts = ["Bengaluru", "Delhi", "Pune"].includes(city);
  // The same three cities have North Indian kitchens, and the other three have biryani.
  const main = hasDesserts ? "Something North Indian" : "A millet khichdi";
  // Delhi has no South Indian kitchen.
  const idli = city === "Delhi" ? "A millet khichdi" : "A plate of idli sambar";
  const vada = city === "Delhi" ? "A millet khichdi" : "A medu vada";
  // Every dessert has dairy or peanut.
  const sweet = hasDesserts && !avoids("dairy", "peanut") && "Something sweet under ₹200";
  // Every biryani without meat has tree nuts or egg, and the veg ones all have nuts.
  const eatsBiryani = diet === "nonveg" || (diet === "eggetarian" && !avoids("tree_nut", "egg"));
  const biryani = !hasDesserts && eatsBiryani && "A biryani";
  // Jain food here is hardly ever spicy.
  const lively = diet === "jain" ? "Something mild under ₹300" : "Something spicy under ₹300";

  switch (meal) {
    case "breakfast":
      return { hint: "Something light under ₹250", buttons: [idli, "A light breakfast in 30 minutes"] };
    case "lunch":
      return { hint: lively, buttons: ["A light lunch in 30 minutes", main] };
    case "snack":
      return { hint: "Something light under ₹250", buttons: [sweet || vada, "A light snack in 30 minutes"] };
    case "dinner":
      return { hint: lively, buttons: ["A light dinner in 30 minutes", biryani || main] };
    case "night":
      return { hint: "Something mild under ₹300", buttons: ["Something light in 30 minutes", sweet || idli] };
  }
}

export type Examples = ReturnType<typeof pickExamples>;
