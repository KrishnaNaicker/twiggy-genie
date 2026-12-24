import { expect, test } from "@playwright/test";

import { API } from "../playwright.config";
import { indianHour, mealAt, pickExamples, type Meal } from "../src/lib/examples";
import { ALLERGENS, CITIES, DIETS } from "../src/lib/food";
import { openChat, box, talk } from "./kitchen";

const MEALS: Meal[] = ["breakfast", "lunch", "snack", "dinner", "night"];
const QUICK = { max_spice: 2, max_eta_minutes: 30 };

// What each example asks for, as the search Genie would make. A new example needs a line here.
const MEANS: Record<string, Record<string, string | number>> = {
  "Something spicy under ₹300": { min_spice: 3, max_price: 300 },
  "Something mild under ₹300": { max_spice: 2, max_price: 300 },
  "Something light under ₹250": { max_spice: 2, max_price: 250 },
  "A light breakfast in 30 minutes": QUICK,
  "A light lunch in 30 minutes": QUICK,
  "A light snack in 30 minutes": QUICK,
  "A light dinner in 30 minutes": QUICK,
  "Something light in 30 minutes": QUICK,
  "A plate of idli sambar": { query: "idli sambar" },
  "A medu vada": { query: "medu vada" },
  "A millet khichdi": { query: "millet khichdi" },
  "A biryani": { query: "biryani" },
  "Something North Indian": { cuisine: "North Indian" },
  "Something sweet under ₹200": { cuisine: "Desserts", max_price: 200 },
};

/** Nobody's allergies, every single one, and every pair. */
const AVOIDED: string[][] = [
  [],
  ...ALLERGENS.map(({ id }) => [id]),
  ...ALLERGENS.flatMap(({ id }, index) => ALLERGENS.slice(index + 1).map((other) => [id, other.id])),
];

for (const city of CITIES) {
  for (const { id: diet } of DIETS) {
    test(`every example has a real answer in ${city} for ${diet}, all day`, async ({ request }) => {
      test.slow();
      const profile = { city, diet, allergens: [], budget: 500 };
      const answer = await request.post(`${API}/api/eval/token`, { data: profile });
      const { token } = await answer.json();

      const wanted = new Map<string, string[]>();
      for (const meal of MEALS) {
        for (const allergens of AVOIDED) {
          const { hint, buttons } = pickExamples({ city, diet, allergens }, meal);
          expect(new Set([hint, ...buttons]).size).toBe(3);
          for (const example of [hint, ...buttons]) wanted.set(`${example}|${allergens}`, allergens);
        }
      }
      for (const [key, allergens] of wanted) {
        const example = key.split("|")[0]!;
        expect(MEANS[example], `${example} has no search to check it with`).toBeDefined();
        const params = new URLSearchParams();
        for (const [name, value] of Object.entries(MEANS[example]!)) params.set(name, String(value));
        for (const allergen of allergens) params.append("avoid", allergen);
        const found = await request.get(`${API}/api/restaurants?${params}`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        const { exact_match, results } = await found.json();
        expect(exact_match, key).toBe(true);
        expect(results[0]?.top_matches[0], key).toMatchObject({ safe_for_you: true });
      }
    });
  }
}

test("the meal goes by the clock in India", () => {
  const at = (utc: string) => mealAt(indianHour(new Date(`2026-12-24T${utc}Z`)));
  expect(["23:29", "23:30", "05:29", "05:30"].map(at)).toEqual(["night", "breakfast", "breakfast", "lunch"]);
  expect(["10:29", "10:30", "13:29", "13:30"].map(at)).toEqual(["lunch", "snack", "snack", "dinner"]);
  expect(["17:29", "17:30", "18:30"].map(at)).toEqual(["dinner", "night", "night"]);
});

for (const [utc, profile, hint, buttons] of [
  ["02:30", { city: "Delhi", diet: "veg" }, "Something light under ₹250", ["A millet khichdi", "A light breakfast in 30 minutes"]],
  ["07:00", { city: "Chennai", diet: "jain" }, "Something mild under ₹300", ["A light lunch in 30 minutes", "A millet khichdi"]],
  ["11:00", { city: "Pune", diet: "veg", allergens: ["dairy", "peanut"] }, "Something light under ₹250", ["A medu vada", "A light snack in 30 minutes"]],
  ["15:00", { city: "Hyderabad", diet: "nonveg" }, "Something spicy under ₹300", ["A light dinner in 30 minutes", "A biryani"]],
  ["19:00", { city: "Delhi", diet: "veg" }, "Something mild under ₹300", ["Something light in 30 minutes", "Something sweet under ₹200"]],
] as const) {
  test(`a new chat at ${utc} UTC has examples for ${profile.city}`, async ({ page }) => {
    // The visitor's own time zone must not matter.
    await page.clock.setFixedTime(new Date(`2026-12-24T${utc}:00Z`));
    await openChat(page, profile);
    await expect(box(page)).toHaveAttribute("placeholder", hint);
    await expect(talk(page).getByRole("listitem")).toHaveText([...buttons]);
  });
}
