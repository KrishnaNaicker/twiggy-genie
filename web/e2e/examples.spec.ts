import { expect, test, type APIRequestContext } from "@playwright/test";

import { API } from "../playwright.config";
import { pickExamples } from "../src/lib/examples";
import { CITIES, DIETS } from "../src/lib/food";
import { openChat, box, talk } from "./kitchen";

// What each example asks for, as the search Genie would make. A new example needs a line here.
const MEANS: Record<string, Record<string, string | number>> = {
  "Something spicy under ₹300": { min_spice: 3, max_price: 300 },
  "Something mild under ₹300": { max_spice: 2, max_price: 300 },
  "A light lunch in 30 minutes": { max_spice: 2, max_eta_minutes: 30 },
  "A plate of idli sambar": { query: "idli sambar" },
  "Something sweet under ₹200": { cuisine: "Desserts", max_price: 200 },
};

async function search(request: APIRequestContext, profile: object, filters: (typeof MEANS)[string]) {
  const answer = await request.post(`${API}/api/eval/token`, { data: profile });
  const { token } = await answer.json();
  const found = await request.get(`${API}/api/restaurants`, {
    headers: { Authorization: `Bearer ${token}` },
    params: filters,
  });
  expect(found.ok()).toBe(true);
  return found.json();
}

for (const city of CITIES) {
  for (const { id: diet } of DIETS) {
    test(`every example has a real answer in ${city} for ${diet}`, async ({ request }) => {
      const { hint, buttons } = pickExamples({ city, diet });
      const examples = [hint, ...buttons];
      expect(new Set(examples).size).toBe(3);
      for (const example of examples) {
        const filters = MEANS[example];
        expect(filters, `${example} has no search to check it with`).toBeDefined();
        const found = await search(request, { city, diet, allergens: [], budget: 500 }, filters!);
        expect(found.exact_match, example).toBe(true);
        const [dish] = found.results.flatMap((place: { top_matches: object[] }) => place.top_matches);
        expect(dish, example).toMatchObject({ safe_for_you: true });
      }
    });
  }
}

test("the demo's peanuts and sesame leave every example an answer", async ({ request }) => {
  const profile = { city: "Delhi", diet: "veg", allergens: ["peanut", "sesame"], budget: 500 };
  const { hint, buttons } = pickExamples({ city: "Delhi", diet: "veg" });
  for (const example of [hint, ...buttons]) {
    expect((await search(request, profile, MEANS[example]!)).results, example).not.toEqual([]);
  }
});

for (const [city, diet, hint, last] of [
  ["Delhi", "veg", "Something spicy under ₹300", "Something sweet under ₹200"],
  ["Chennai", "jain", "Something mild under ₹300", "A plate of idli sambar"],
] as const) {
  test(`a new chat shows the examples for ${city} and ${diet}`, async ({ page }) => {
    await openChat(page, { city, diet });
    await expect(box(page)).toHaveAttribute("placeholder", hint);
    await expect(talk(page).getByRole("listitem")).toHaveText(["A light lunch in 30 minutes", last]);
    await expect(page.getByText("no nuts")).toBeHidden();
  });
}
