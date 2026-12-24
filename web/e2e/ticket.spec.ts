import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

import { API } from "../playwright.config";
import {
  box,
  changeProfile,
  countOrders,
  openChat,
  orderButton,
  say,
  stamps,
  talk,
  ticket,
  unchecked,
} from "./kitchen";
import { alert } from "./people";

const SPICY = "Something spicy under ₹300, here in 30 minutes. I’m veg, no peanuts.";
const DEMO = { allergens: ["peanut", "sesame"] };

test("limits are only marks until the preview stamps them", async ({ page }) => {
  await openChat(page, DEMO);
  await say(page, SPICY);

  // These come with the first cart event, before any check of the whole order.
  await expect(unchecked(page).getByRole("listitem")).toHaveText([
    /^Veg\s*Not checked yet$/,
    /^No peanuts\s*Not checked yet$/,
    /^Under ₹300\s*Not checked yet$/,
    /^30 min\s*Not checked yet$/,
  ]);
  await expect(talk(page).getByText("room for one more dish").first()).toBeVisible();
  await expect(stamps(page)).toBeHidden();
  await expect(orderButton(page)).toBeHidden();
  const plain = await unchecked(page).getByText("Veg").evaluate((mark) => {
    const { borderStyle, boxShadow, transform } = getComputedStyle(mark);
    return { borderStyle, boxShadow, transform };
  });
  expect(plain).toEqual({ borderStyle: "dashed", boxShadow: "none", transform: "none" });

  await say(page, "Add their pani puri too.");
  await expect(stamps(page).getByRole("listitem")).toHaveText([
    /^Veg\s*Every dish$/,
    /^No peanuts\s*None listed$/,
    /^Under ₹300\s*₹28 to spare$/,
    /^30 min\s*8 min to spare$/,
  ]);
  await expect(unchecked(page)).toBeHidden();
  const stamped = await stamps(page).getByText("Veg").evaluate((mark) => {
    const { borderStyle, boxShadow, transform } = getComputedStyle(mark);
    return { borderStyle, hasInnerLine: boxShadow !== "none", tilted: transform !== "none" };
  });
  expect(stamped).toEqual({ borderStyle: "solid", hasInnerLine: true, tilted: true });
});

test("a finished ticket shows everything, and sesame needs its own tick", async ({ page }) => {
  const token = await openChat(page, DEMO);
  await say(page, SPICY);
  await expect(talk(page).getByText("room for one more dish").first()).toBeVisible();
  await say(page, "Add their pani puri too.");

  await expect(page.getByRole("heading", { name: "Your ticket is ready" })).toBeVisible();
  const paper = ticket(page);
  await expect(paper.getByRole("heading", { name: "Chaat Corner 45" })).toBeVisible();
  for (const words of [
    "Rated 4.4",
    "1 Pav Bhaji (Regular)",
    "Spice 4 of 5. Has gluten, dairy.",
    "1 Pani Puri (Combo)",
    "₹272",
    "22 min",
    "Not confirmed",
    "No sesame.",
    "Delhi centre (test address), Delhi",
  ]) {
    await expect(paper.getByText(words, { exact: true })).toBeVisible();
  }
  await expect(paper.getByRole("img", { name: "Veg", exact: true })).toHaveCount(2);
  await expect(paper.getByText(/Tick the box to order\. Good until \d+:\d\d/)).toBeVisible();
  await expect(orderButton(page)).toBeDisabled();

  const tick = page.getByRole("checkbox", { name: "I understand sesame isn't confirmed" });
  await tick.check();
  await expect(orderButton(page)).toBeEnabled();
  await tick.uncheck();
  await expect(orderButton(page)).toBeDisabled();
  expect(await countOrders(page, token)).toBe(0);

  await tick.check();
  await orderButton(page).dblclick();
  await expect(page.getByRole("heading", { name: "Order placed" })).toBeVisible();
  await expect(talk(page).getByText("Order placed.").first()).toBeVisible();
  expect(await countOrders(page, token)).toBe(1);
});

test("the chat says how far over budget a ticket is, also after a reload", async ({ page }) => {
  await openChat(page);
  await say(page, "twenty pav bhajis");
  const line = talk(page).getByText("This is ₹2,220 over your ₹500 budget.").first();
  await expect(line).toBeVisible();

  await page.reload();
  await expect(line).toBeVisible();
});

test("each warning has its own tick box", async ({ page }) => {
  await openChat(page, { allergens: ["sesame"] });
  await say(page, "twenty pav bhajis");
  await expect(page.getByRole("checkbox")).toHaveCount(3);
  await expect(page.getByText("which is above ₹2,000")).toBeVisible();
  await expect(page.getByText("which is over my ₹500 budget")).toBeVisible();
  await expect(ticket(page).getByText("₹2,720", { exact: true })).toHaveCount(2);
  await expect(orderButton(page)).toHaveText("Place order for ₹2,720");
  await expect(page.locator("body")).not.toContainText("₹2720");

  for (const tick of await page.getByRole("checkbox").all()) {
    await expect(orderButton(page)).toBeDisabled();
    await tick.check();
  }
  await expect(orderButton(page)).toBeEnabled();
});

test("an allergen the user mentioned is pointed out", async ({ page }) => {
  await openChat(page, { allergens: [] });
  await say(page, "bhel puri with peanut");
  await expect(ticket(page).getByText("Has peanut", { exact: true })).toBeVisible();
  await expect(ticket(page).getByText("You mentioned peanut.")).toBeVisible();
  await expect(orderButton(page)).toBeEnabled();
});

test("the ticket comes back after a reload with its boxes empty", async ({ page }) => {
  await openChat(page, DEMO);
  await say(page, "a pav bhaji please");
  await page.getByRole("checkbox").check();
  const before = await ticket(page).innerText();

  await page.reload();

  await expect(orderButton(page)).toBeDisabled();
  await expect(page.getByRole("checkbox")).not.toBeChecked();
  expect((await ticket(page).innerText()).replace(/\s+/g, " ")).toContain("Not confirmed No sesame.");
  expect(before).toContain("Not confirmed");
});

test("a placed order comes back after a reload with its ticket", async ({ page }) => {
  await openChat(page);
  await say(page, "a pav bhaji please");
  await orderButton(page).click();
  await expect(page.getByRole("heading", { name: "Order placed" })).toBeVisible();

  await page.reload();

  await expect(page.getByRole("heading", { name: "Order placed" })).toBeVisible();
  await expect(ticket(page).getByText("1 Pav Bhaji (Regular)")).toBeVisible();
  await expect(ticket(page).getByText(/^Order ORD-/)).toBeVisible();
  await expect(orderButton(page)).toBeHidden();
  await expect(talk(page).getByText("place_order")).toBeVisible();
});

test("a ticket that runs out loses its stamps and offers a fresh one", async ({ page }) => {
  await page.clock.install();
  const token = await openChat(page, DEMO);
  await say(page, "a pav bhaji please");
  await expect(stamps(page)).toBeVisible();
  await page.getByRole("checkbox").check();

  await page.clock.runFor(301_000);

  await expect(page.getByRole("heading", { name: "This ticket ran out of time" })).toBeVisible();
  await expect(stamps(page)).toBeHidden();
  await expect(orderButton(page)).toBeHidden();
  await page.getByRole("button", { name: "Get a fresh ticket" }).click();
  await expect(talk(page).getByText("Here's a fresh ticket.").first()).toBeVisible();
  await expect(stamps(page)).toBeVisible();
  await expect(page.getByRole("checkbox")).not.toBeChecked();
  expect(await countOrders(page, token)).toBe(0);
});

test("sesame added on the profile page has to be accepted on the waiting ticket", async ({ page }) => {
  const token = await openChat(page);
  await say(page, "a pav bhaji please");
  await expect(orderButton(page)).toBeEnabled();

  await page.getByRole("link", { name: "Profile" }).click();
  await page.getByLabel("Anything else").fill("sesame");
  await page.getByRole("button", { name: "Save changes" }).click();
  await page.getByRole("link", { name: "Back to the chat" }).click();

  // The old ticket no longer counts, so it can't be ordered from here.
  await expect(page.getByRole("heading", { name: "Your order so far" })).toBeVisible();
  await expect(orderButton(page)).toBeHidden();
  await page.getByRole("button", { name: "Check this order" }).click();
  await expect(ticket(page).getByText("No sesame.")).toBeVisible();
  await expect(orderButton(page)).toBeDisabled();
  expect(await countOrders(page, token)).toBe(0);
});

test("a budget lowered in another tab stops the order that was on screen", async ({ page }) => {
  const token = await openChat(page);
  await say(page, "a pav bhaji please");
  await expect(orderButton(page)).toBeEnabled();
  await changeProfile(page, token, { budget: 100 });

  await orderButton(page).click();

  await expect(talk(page).getByText("Your profile changed since that ticket").first()).toBeVisible();
  await expect(page.getByRole("checkbox", { name: /over my ₹100 budget/ })).not.toBeChecked();
  await expect(orderButton(page)).toBeDisabled();
  expect(await countOrders(page, token)).toBe(0);
});

test("an order whose answer got lost is looked up and never sent again", async ({ page }) => {
  const token = await openChat(page);
  await say(page, "a pav bhaji please");
  let sent = 0;
  await page.route(`${API}/**/order`, async (route) => {
    if (route.request().method() !== "POST") return route.continue();
    sent++;
    await route.fetch();
    await route.abort();
  });
  await orderButton(page).click();

  await expect(page.getByRole("heading", { name: "Order placed" })).toBeVisible();
  await expect(alert(page)).toBeHidden();
  expect(sent).toBe(1);
  expect(await countOrders(page, token)).toBe(1);
});

test("an order that never arrived says that nothing was ordered", async ({ page }) => {
  const token = await openChat(page);
  await say(page, "a pav bhaji please");
  await page.route(`${API}/**/order`, (route) => route.abort());
  await orderButton(page).click();

  await expect(alert(page)).toContainText("I checked, and nothing was ordered.");
  await expect(page.getByRole("button", { name: "Try again" })).toBeHidden();
  expect(await countOrders(page, token)).toBe(0);

  await page.unroute(`${API}/**/order`);
  await orderButton(page).click();
  await expect(page.getByRole("heading", { name: "Order placed" })).toBeVisible();
  expect(await countOrders(page, token)).toBe(1);
});

test("with the server gone, trying again only looks the order up", async ({ page }) => {
  const token = await openChat(page);
  await say(page, "a pav bhaji please");
  await expect(orderButton(page)).toBeEnabled();
  await page.route(`${API}/**`, (route) => route.abort());
  await orderButton(page).click();
  await expect(alert(page)).toContainText("I can’t reach the kitchen right now");

  await page.unroute(`${API}/**`);
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(alert(page)).toContainText("I checked, and nothing was ordered.");
  expect(await countOrders(page, token)).toBe(0);
});

test("the ticket can be ordered with the keyboard alone", async ({ page }) => {
  await openChat(page, DEMO);
  await say(page, "a pav bhaji please");
  await expect(orderButton(page)).toBeVisible();
  await expect(box(page)).toBeFocused();
  const tick = page.getByRole("checkbox");
  for (let tabs = 0; tabs < 10 && !(await tick.evaluate((el) => el === document.activeElement)); tabs++) {
    await page.keyboard.press("Tab");
  }
  await page.keyboard.press("Space");
  await page.keyboard.press("Tab");
  await expect(orderButton(page)).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: "Order placed" })).toBeVisible();
});

test("a cart that no longer fits the profile says why", async ({ page }) => {
  const token = await openChat(page, { allergens: [] });
  await say(page, "bhel puri with peanut");
  await expect(orderButton(page)).toBeVisible();
  await changeProfile(page, token, { allergens: ["peanut"] });
  await page.reload();
  await expect(ticket(page).getByText("Contains peanut.")).toBeVisible();
  await expect(orderButton(page)).toBeHidden();
});

for (const [width, height] of [
  [1440, 900],
  [1366, 768],
] as const) {
  test(`the finished ticket fits and is accessible at ${width} px`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await page.emulateMedia({ reducedMotion: "reduce" });
    await openChat(page, DEMO);
    await say(page, SPICY);
    await expect(talk(page).getByText("room for one more dish").first()).toBeVisible();
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
    await say(page, "Add their pani puri too.");
    await expect(orderButton(page)).toBeInViewport({ ratio: 1 });
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  });
}

for (const width of [1440, 390]) {
  test(`two stamps stay together on the left at ${width} px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await openChat(page);
    await say(page, "a pav bhaji please");
    await expect(page.getByRole("heading", { name: "Your ticket is ready" })).toBeVisible();
    if (width < 900) await page.getByRole("button", { name: "Show ticket" }).click();

    const marks = stamps(page).getByRole("listitem");
    await expect(marks).toHaveCount(2);
    // Measured in one go, because the sheet may still be sliding up.
    const [first, second] = await marks.evaluateAll((all) => all.map((mark) => mark.getBoundingClientRect()));
    expect(second!.y).toBe(first!.y);
    expect(second!.x - first!.right).toBeLessThan(50);
  });
}
