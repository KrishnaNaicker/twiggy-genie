import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

import { API } from "../playwright.config";
import { changeProfile, countOrders, openChat, orderButton, say, talk, ticket } from "./kitchen";
import { alert, call } from "./people";

const REFUSAL = "Something in the cart doesn't fit your diet, so nothing was ordered.";
const pressed = (page: Page) => talk(page).getByText("Pressed Place order on the ticket.");
const remove = (page: Page) => ticket(page).getByRole("button", { name: "Remove this dish" });
const swap = (page: Page) => ticket(page).getByRole("button", { name: "Ask Genie to swap it" });

/** Get a ticket for a chicken biryani, and go veg in another tab. */
async function getMisfit(page: Page): Promise<string> {
  const token = await openChat(page, { diet: "nonveg", allergens: [], city: "Hyderabad" });
  await say(page, "a chicken biryani please");
  await expect(orderButton(page)).toBeEnabled();
  await changeProfile(page, token, { diet: "veg" });
  return token;
}

test("a refused order shows Genie's answer once and nothing else", async ({ page }) => {
  const token = await getMisfit(page);
  await orderButton(page).click();

  await expect(talk(page).getByText(REFUSAL).first()).toBeVisible();
  // The site looks at the cart again after a refusal, so give a second message time to appear.
  await expect(remove(page)).toBeVisible();
  await expect(pressed(page)).toHaveCount(1);
  await expect(alert(page)).toBeHidden();
  await expect(page.getByText("That didn’t go through.")).toBeHidden();
  expect(await countOrders(page, token)).toBe(0);

  await page.reload();
  await expect(talk(page).getByText(REFUSAL).first()).toBeVisible();
  await expect(pressed(page)).toHaveCount(1);
});

test("a refusal still stands alone if the look at the cart fails", async ({ page }) => {
  await getMisfit(page);
  await page.route(`${API}/api/genie/conversations/*`, (route) => route.abort());
  await orderButton(page).click();
  await expect(talk(page).getByText(REFUSAL).first()).toBeVisible();
  await page.waitForTimeout(500);
  await expect(pressed(page)).toHaveCount(1);
  await expect(alert(page)).toBeHidden();
});

test("a refused fresh ticket stops offering the old one", async ({ page }) => {
  await getMisfit(page);
  await say(page, "yes");
  await expect(talk(page).getByText(REFUSAL).first()).toBeVisible();
  await expect(orderButton(page)).toBeHidden();
  await expect(remove(page)).toBeVisible();
});

test("a server error while ordering is looked up and shown once", async ({ page }) => {
  await getMisfit(page);
  const failure = { code: "SHOP_UNAVAILABLE", message: "I can't reach the kitchen.", retryable: true };
  await page.route(`${API}/**/order`, (route) =>
    route.fulfill({
      headers: { "Access-Control-Allow-Origin": "*", "Content-Type": "text/event-stream" },
      body: `event: error\ndata: ${JSON.stringify(failure)}\n\n`,
    }),
  );
  await orderButton(page).click();
  await expect(alert(page)).toContainText("I checked, and nothing was ordered.");
  await expect(pressed(page)).toHaveCount(1);
});

test("a dish that no longer fits can be removed", async ({ page }) => {
  const token = await getMisfit(page);
  await page.reload();

  await expect(page.getByRole("heading", { name: "A dish doesn’t fit" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Check this order" })).toBeHidden();
  await expect(orderButton(page)).toBeHidden();
  await expect(swap(page)).toBeVisible();
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);

  await remove(page).click();
  await expect(ticket(page).getByText("Dishes show up here as Genie adds them.")).toBeVisible();
  expect((await call(page.request, token, "/api/cart")).lines).toEqual([]);
});

test("the dishes that do fit stay, and can be checked again", async ({ page }) => {
  const token = await openChat(page, { allergens: [] });
  await say(page, "a pav bhaji please");
  await expect(orderButton(page)).toBeVisible();
  await say(page, "bhel puri with peanut");
  await expect(ticket(page).getByText("1 Bhel Puri (Combo)")).toBeVisible();
  await changeProfile(page, token, { allergens: ["peanut"] });
  await page.reload();

  await expect(remove(page)).toHaveCount(1);
  await remove(page).click();
  await expect(ticket(page).getByText("1 Bhel Puri (Combo)")).toBeHidden();
  await page.getByRole("button", { name: "Check this order" }).click();
  await expect(orderButton(page)).toHaveText("Place order for ₹136");
});

test("Genie can be asked to swap it", async ({ page }) => {
  await getMisfit(page);
  await page.reload();
  await swap(page).click();
  await expect(ticket(page).getByText("1 Veg Dum Biryani (Special)")).toBeVisible();
  await expect(ticket(page).getByText("Hyderabadi Chicken Biryani")).toBeHidden();
  await expect(orderButton(page)).toHaveText("Place order for ₹228");
});

test("a removal that fails says so and leaves the dish", async ({ page }) => {
  await getMisfit(page);
  await page.reload();
  await expect(remove(page)).toBeVisible();
  await page.route(`${API}/api/cart/items/*`, (route) => route.abort());
  await remove(page).click();
  await expect(ticket(page).getByText("I can’t reach the kitchen right now.")).toBeVisible();
  await expect(remove(page)).toBeEnabled();
});

test("on a phone, asking for a swap opens the chat", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 640 });
  const token = await openChat(page, { diet: "nonveg", allergens: [], city: "Hyderabad" });
  await say(page, "a chicken biryani please");
  await expect(page.getByRole("heading", { name: "Your ticket is ready" })).toBeVisible();
  await changeProfile(page, token, { diet: "veg" });
  await page.reload();
  await page.getByRole("button", { name: "Show ticket" }).click();
  await swap(page).click();
  await expect(page.getByRole("button", { name: "Show ticket" })).toBeVisible();
  await expect(talk(page).getByText("Swapped it for a Veg Dum Biryani").first()).toBeInViewport();
});
