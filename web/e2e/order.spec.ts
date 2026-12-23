import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

import { API } from "../playwright.config";
import {
  countOrders,
  letTimePass,
  openChat,
  orderButton,
  placeOrder,
  say,
  talk,
  ticket,
} from "./kitchen";

const title = (page: Page, name: string) => page.getByRole("heading", { name, exact: true });
const progress = (page: Page) => talk(page).getByRole("group", { name: "Order progress" });
const now = (page: Page) => progress(page).locator("[aria-current=step]");
const cancelButton = (page: Page) => ticket(page).getByRole("button", { name: "Cancel order" });

async function latestOrder(page: Page): Promise<string> {
  // The sheet may be shut, and then roles can't find it.
  const id = await page.locator("#ticket").getByText(/^Order ORD-/).textContent();
  return id!.replace("Order ", "");
}

const liftsRunning = (page: Page) =>
  page.evaluate(() =>
    document
      .getAnimations()
      .filter((animation) => (animation as CSSAnimation).animationName?.includes("lift"))
      .map((animation) => animation.effect!.getComputedTiming().duration),
  );

test("the lid lifts once, for under a second, and never after a reload", async ({ page }) => {
  await openChat(page);
  await say(page, "a pav bhaji please");
  await expect(orderButton(page)).toBeEnabled();
  expect(await liftsRunning(page)).toEqual([]);

  await orderButton(page).click();
  await expect.poll(() => liftsRunning(page), { intervals: [30] }).toHaveLength(1);
  expect((await liftsRunning(page))[0] ?? 0).toBeLessThan(1000);
  await expect.poll(() => liftsRunning(page)).toEqual([]);

  await page.reload();
  await expect(title(page, "Order placed")).toBeVisible();
  expect(await liftsRunning(page)).toEqual([]);
});

test("with reduced motion the lid stays still", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await openChat(page);
  await placeOrder(page);
  expect(await liftsRunning(page)).toEqual([]);
});

test("the chat and the ticket follow the order to the door", async ({ page }) => {
  await openChat(page);
  const order = await placeOrder(page);
  await expect(now(page)).toContainText("Order placed");
  await expect(page.getByText(/^About \d+ min to your door\.$/).first()).toBeVisible();

  for (const [seconds, stage] of [
    [31, "The kitchen has your order"],
    [60, "Being cooked"],
    [40, "On the way"],
    [45, "Delivered"],
  ] as const) {
    await letTimePass(page, order, seconds);
    await expect(title(page, stage)).toBeVisible();
    await expect(now(page)).toContainText(stage);
  }

  await expect(progress(page).getByRole("listitem")).toHaveCount(5);
  await expect(page.getByText("Enjoy your food.")).toBeVisible();
  await expect(cancelButton(page)).toBeHidden();
  await expect(ticket(page).getByText("Arrives in about")).toBeHidden();
});

for (const [width, height] of [
  [1366, 768],
  [360, 740],
] as const) {
  test(`a long chat stays at the order's latest news at ${width} px`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await openChat(page, { allergens: ["peanut", "sesame"] });
    const phone = width < 900;
    for (let round = 0; round < 3; round++) {
      await say(page, "Something spicy under ₹300, here in 30 minutes. I’m veg, no peanuts.");
      await say(page, "Add their pani puri too.");
      await expect(title(page, "Your ticket is ready")).toBeVisible();
      if (phone) await page.getByRole("button", { name: "Show ticket" }).click();
      await page.getByRole("checkbox").check();
      await orderButton(page).click();
      await expect(title(page, "Order placed")).toBeVisible();
      if (phone) await page.getByRole("button", { name: "Hide ticket" }).click();
      await expect(now(page)).toBeInViewport({ ratio: 0.9 });
      await letTimePass(page, await latestOrder(page), 142);
      await expect(now(page)).toContainText("On the way");
      await expect(now(page)).toBeInViewport({ ratio: 0.9 });
    }
  });
}

test("a reload during delivery goes on tracking", async ({ page }) => {
  await openChat(page);
  const order = await placeOrder(page);
  await letTimePass(page, order, 132);
  await expect(title(page, "On the way")).toBeVisible();

  await page.reload();

  await expect(title(page, "On the way")).toBeVisible();
  await expect(progress(page).getByRole("listitem")).toHaveCount(4);
  await expect(ticket(page).getByText("1 Pav Bhaji (Regular)")).toBeVisible();
  await letTimePass(page, order, 60);
  await expect(title(page, "Delivered")).toBeVisible();
  await expect(now(page)).toContainText("Delivered");
});

test("an order can be cancelled before the kitchen starts", async ({ page }) => {
  await openChat(page);
  await placeOrder(page);
  await expect(ticket(page).getByText("You can cancel until the kitchen starts cooking.")).toBeVisible();
  await cancelButton(page).dblclick();

  await expect(title(page, "Cancelled")).toBeVisible();
  await expect(now(page)).toContainText("Cancelled");
  await expect(page.getByText("Nothing is on its way.")).toBeVisible();
  await expect(cancelButton(page)).toBeHidden();
  await expect(ticket(page).getByText("too late")).toBeHidden();

  await page.reload();
  await expect(title(page, "Cancelled")).toBeVisible();
});

test("cancelling goes away once the kitchen cooks", async ({ page }) => {
  await openChat(page);
  const order = await placeOrder(page);
  await expect(cancelButton(page)).toBeVisible();
  await letTimePass(page, order, 91);
  await expect(title(page, "Being cooked")).toBeVisible();
  await expect(cancelButton(page)).toBeHidden();
});

test("a cancellation that came too late says so", async ({ page }) => {
  await openChat(page);
  const order = await placeOrder(page);
  await expect(cancelButton(page)).toBeVisible();
  await page.route(`${API}/**/cancel`, async (route) => {
    if (route.request().method() === "POST") await letTimePass(page, order, 91);
    await route.continue();
  });
  await cancelButton(page).click();
  await expect(ticket(page).getByText("It’s too late to cancel.")).toBeVisible();
  await expect(title(page, "Being cooked")).toBeVisible();
});

test("a cancellation whose answer got lost is looked up", async ({ page }) => {
  await openChat(page);
  await placeOrder(page);
  await expect(cancelButton(page)).toBeVisible();
  await page.route(`${API}/**/cancel`, async (route) => {
    if (route.request().method() !== "POST") return route.continue();
    await route.fetch();
    await route.abort();
  });
  await cancelButton(page).click();
  await expect(title(page, "Cancelled")).toBeVisible();
  await expect(ticket(page).getByText("I can’t reach the kitchen")).toBeHidden();
});

test("lost live updates say so and come back by themselves", async ({ page }) => {
  await openChat(page);
  const order = await placeOrder(page);
  await expect(now(page)).toContainText("Order placed");
  await page.route(`${API}/**/events`, (route) => route.abort());
  await page.reload();
  await expect(ticket(page).getByText("Live updates are paused.")).toBeVisible();
  // The order itself is still on the screen.
  await expect(title(page, "Order placed")).toBeVisible();

  await letTimePass(page, order, 91);
  await page.unroute(`${API}/**/events`);
  await expect(title(page, "Being cooked")).toBeVisible({ timeout: 10_000 });
  await expect(ticket(page).getByText("Live updates are paused.")).toBeHidden();
});

test("a yes in the chat places the order too", async ({ page }) => {
  const token = await openChat(page);
  await say(page, "a pav bhaji please");
  await expect(orderButton(page)).toBeEnabled();
  await say(page, "yes");
  await expect(title(page, "Order placed")).toBeVisible();
  await expect(progress(page)).toBeVisible();
  expect(await countOrders(page, token)).toBe(1);
});

test("after an order, the next dish starts a new ticket and tracking goes on", async ({ page }) => {
  await openChat(page, { allergens: [] });
  const order = await placeOrder(page);
  await expect(now(page)).toContainText("Order placed");
  await say(page, "bhel puri with peanut");
  await expect(title(page, "Your ticket is ready")).toBeVisible();
  await expect(ticket(page).getByText("1 Bhel Puri (Combo)")).toBeVisible();

  await letTimePass(page, order, 91);
  await expect(now(page)).toContainText("Being cooked");
  await expect(title(page, "Your ticket is ready")).toBeVisible();
});

test("after ordering, the warning about sesame turns into a calm note", async ({ page }) => {
  await openChat(page, { allergens: ["peanut", "sesame"] });
  await say(page, "a pav bhaji please");
  await expect(ticket(page).getByText("Not confirmed", { exact: true })).toBeVisible();
  await expect(ticket(page).getByText("Ask the restaurant first.")).toBeVisible();
  await page.getByRole("checkbox").check();
  await orderButton(page).click();

  const note = ticket(page).getByText("The menu doesn’t list sesame. You chose to order anyway.");
  for (const when of ["live", "after a reload"]) {
    if (when !== "live") await page.reload();
    await expect(title(page, "Order placed")).toBeVisible();
    await expect(note).toBeVisible();
    await expect(note).toHaveCSS("color", "rgb(83, 98, 90)");
    await expect(note).toHaveCSS("border-style", "none");
    await expect(ticket(page).getByText("Not confirmed", { exact: true })).toBeHidden();
    await expect(ticket(page).getByText("Ask the restaurant first.")).toBeHidden();
    // Only what was really checked is a stamp.
    const checked = ticket(page).getByRole("list", { name: "Checked", exact: true });
    await expect(checked).not.toContainText("sesame");
  }
});

test("no focus box appears by itself after ordering with the mouse", async ({ page }) => {
  await openChat(page);
  await say(page, "a pav bhaji please");
  await orderButton(page).click();
  await expect(title(page, "Order placed")).toBeVisible();
  await expect(cancelButton(page)).toBeVisible();
  await expect(title(page, "Order placed")).not.toBeFocused();
  await expect(title(page, "Order placed")).toHaveCSS("outline-style", "none");
});

test("the keyboard lands on the news after ordering", async ({ page }) => {
  await openChat(page);
  await say(page, "a pav bhaji please");
  await expect(orderButton(page)).toBeEnabled();
  await orderButton(page).focus();
  await page.keyboard.press("Enter");
  await expect(title(page, "Order placed")).toBeFocused();
  await expect(title(page, "Order placed")).toHaveCSS("outline-style", "solid");
  // The button comes with the first news from the kitchen.
  await expect(cancelButton(page)).toBeVisible();
  await page.keyboard.press("Tab");
  await expect(cancelButton(page)).toBeFocused();
});

for (const width of [1440, 390]) {
  test(`a placed order is accessible and fits at ${width} px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.emulateMedia({ reducedMotion: "reduce" });
    await openChat(page);
    await say(page, "a pav bhaji please");
    await expect(title(page, "Your ticket is ready")).toBeVisible();
    if (width < 900) await page.getByRole("button", { name: "Show ticket" }).click();
    await orderButton(page).click();
    await expect(cancelButton(page)).toBeInViewport({ ratio: 0.99 });
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
    const scroll = await page.evaluate(() => document.documentElement.scrollWidth);
    expect(scroll).toBeLessThanOrEqual(width);
  });
}
