import { expect, test, type Page } from "@playwright/test";

import { countOrders, openChat, orderButton, say, talk, ticket } from "./kitchen";
import { storedToken } from "./people";

const usual = (page: Page) => page.getByRole("button", { name: /^Your usual from/ });

/** Order a pav bhaji the way anyone would, then start a new chat. */
async function orderOnce(page: Page) {
  await say(page, "a pav bhaji please");
  await expect(orderButton(page)).toBeVisible();
  for (const box of await ticket(page).getByRole("checkbox").all()) await box.check();
  await orderButton(page).click();
  await expect(ticket(page).getByText(/^Order ORD-/)).toBeVisible();
  await page.getByRole("button", { name: "New chat" }).click();
  await expect(talk(page)).toContainText("What are you hungry for?");
}

test("after two real orders in the demo account, the usual is one press away", async ({ page }) => {
  test.slow();
  await page.goto("/");
  await page.getByRole("button", { name: "Try a demo profile" }).click();
  await expect(talk(page)).toContainText("What are you hungry for?");
  await orderOnce(page);
  await expect(usual(page)).toBeHidden();
  await orderOnce(page);

  // It is still there when somebody opens the demo again.
  await page.goto("/");
  await page.getByRole("button", { name: "Try a demo profile" }).click();
  await expect(usual(page)).toHaveText("Your usual from Chaat Corner 45");
  await expect(talk(page)).toContainText("1 Pav Bhaji (Regular), ₹136");
  const token = (await storedToken(page))!;
  expect(await countOrders(page, token)).toBe(2);

  await usual(page).click();
  await expect(talk(page)).toContainText("Here's your usual, checked again today.");
  await expect(talk(page)).toContainText("Not confirmed: sesame.");
  await expect(orderButton(page)).toBeDisabled();
  expect(await countOrders(page, token)).toBe(2);

  await ticket(page).getByRole("checkbox").check();
  await orderButton(page).click();
  await expect(ticket(page).getByText(/^Order ORD-/)).toBeVisible();
  expect(await countOrders(page, token)).toBe(3);

  await page.reload();
  await expect(talk(page)).toContainText("Asked for the usual.");
});

test("a new user and a cart in use get no offer", async ({ page }) => {
  await openChat(page, { allergens: [] });
  await expect(talk(page)).toContainText("What are you hungry for?");
  await expect(usual(page)).toBeHidden();
  await orderOnce(page);
  await orderOnce(page);
  await expect(usual(page)).toBeVisible();

  await say(page, "a pav bhaji please");
  await expect(orderButton(page)).toBeVisible();
  await page.getByRole("button", { name: "New chat" }).click();
  await expect(talk(page)).toContainText("What are you hungry for?");
  await expect(usual(page)).toBeHidden();
});
