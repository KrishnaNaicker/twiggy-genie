import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

import { box, changeProfile, countOrders, openChat, orderButton, say, stamps, talk, ticket } from "./kitchen";

test.use({ viewport: { width: 390, height: 844 }, hasTouch: true });

const DEMO = { allergens: ["peanut", "sesame"] };
const show = (page: Page) => page.getByRole("button", { name: "Show ticket" });
const bar = (page: Page) => page.getByText("₹136, about 20 min", { exact: true });
const hide = (page: Page) => page.getByRole("button", { name: "Hide ticket" });

async function getTicket(page: Page, profile: object = {}): Promise<string> {
  const token = await openChat(page, { ...profile });
  await say(page, "a pav bhaji please");
  await expect(page.getByRole("heading", { name: "Your ticket is ready" })).toBeVisible();
  return token;
}

test("the ticket stays shut and its bar says what is on it", async ({ page }) => {
  await getTicket(page, DEMO);

  await expect(bar(page)).toBeInViewport();
  await expect(talk(page).getByText("Shall I place the order?").first()).toBeInViewport();
  await expect(box(page)).toBeInViewport({ ratio: 1 });
  await expect(orderButton(page)).toBeHidden();
});

test("a tap anywhere on the bar opens it, and Escape shuts it", async ({ page }) => {
  await getTicket(page, DEMO);
  await bar(page).tap({ force: true });

  await expect(hide(page)).toHaveAttribute("aria-expanded", "true");
  await expect(stamps(page)).toBeVisible();
  await expect(page.getByText("Nothing is ordered yet.")).toBeVisible();
  // The chat behind it can't be reached until it is shut again.
  await box(page).focus();
  await expect(box(page)).not.toBeFocused();
  await expect(page.getByRole("link", { name: "Profile" })).toBeVisible();

  await page.keyboard.press("Escape");
  await expect(show(page)).toBeFocused();
  await expect(ticket(page)).toBeHidden();
  await expect(box(page)).toBeVisible();
});

test("the open sheet covers the chat's fade", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await getTicket(page, DEMO);
  await show(page).tap();
  await expect(stamps(page)).toBeVisible();

  // The colour that is really painted near the top of the sheet, right where the fade is.
  const shot = await page.screenshot({ clip: { x: 200, y: 72, width: 1, height: 1 } });
  const colour = await page.evaluate(async (data) => {
    const image = new Image();
    image.src = `data:image/png;base64,${data}`;
    await image.decode();
    const canvas = Object.assign(document.createElement("canvas"), { width: 1, height: 1 });
    const brush = canvas.getContext("2d")!;
    brush.drawImage(image, 0, 0);
    return [...brush.getImageData(0, 0, 1, 1).data.slice(0, 3)];
  }, shot.toString("base64"));
  // Banana-leaf green, with or without one of its faint lines.
  expect(colour[0]).toBeLessThan(50);
  expect(colour[1]).toBeGreaterThan(70);
});

test("the profile line fits on one line", async ({ page }) => {
  await openChat(page, DEMO);
  const line = talk(page).getByText("Delivering to Delhi. Veg, no peanuts or sesame.");
  await expect(line).toBeVisible();
  expect((await line.boundingBox())!.height).toBeLessThan(26);
});

test("an order can be placed from the sheet", async ({ page }) => {
  const token = await getTicket(page, DEMO);
  await show(page).tap();
  await expect(orderButton(page)).toBeDisabled();
  await page.getByText("I understand sesame isn't confirmed").tap();
  await orderButton(page).tap();

  await expect(page.getByRole("heading", { name: "Order placed" })).toBeVisible();
  await expect(hide(page)).toBeVisible();
  expect(await countOrders(page, token)).toBe(1);
});

test("a ticket that has to be asked again shuts the sheet, so the reason shows", async ({ page }) => {
  const token = await getTicket(page);
  await changeProfile(page, token, { budget: 100 });
  await show(page).tap();
  await orderButton(page).tap();

  await expect(show(page)).toBeVisible();
  await expect(talk(page).getByText("Your profile changed since that ticket").first()).toBeInViewport();
  await show(page).tap();
  await expect(page.getByRole("checkbox")).not.toBeChecked();
  expect(await countOrders(page, token)).toBe(0);
});

for (const [width, height] of [
  [390, 844],
  [360, 740],
  [320, 568],
] as const) {
  test(`the sheet fits and is accessible at ${width}×${height}`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await page.emulateMedia({ reducedMotion: "reduce" });
    await openChat(page, DEMO);
    await say(page, "Something spicy under ₹300, here in 30 minutes. I'm veg, no peanuts.");
    await expect(talk(page).getByText("room for one more dish").first()).toBeVisible();
    await say(page, "Add their pani puri too.");
    await expect(page.getByRole("heading", { name: "Your ticket is ready" })).toBeVisible();
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);

    await show(page).click();
    await expect(stamps(page)).toBeVisible();
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
    // Everything is on the first screen, except on the very smallest phones.
    if (height < 740) await orderButton(page).scrollIntoViewIfNeeded();
    await expect(orderButton(page)).toBeInViewport({ ratio: 0.99 });
    const scroll = await page.evaluate(() => document.documentElement.scrollWidth);
    expect(scroll).toBeLessThanOrEqual(width);
    const paper = await ticket(page).evaluate((el) => el.scrollWidth - el.clientWidth);
    expect(paper).toBeLessThanOrEqual(0);
  });
}

for (const [message, boxes] of [
  ["a pav bhaji please", 1],
  ["twenty pav bhajis", 3],
] as const) {
  test(`at 360×640 the order button is in view with ${boxes} to tick, and all else scrolls`, async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 640 });
    await page.emulateMedia({ reducedMotion: "reduce" });
    await openChat(page, DEMO);
    await say(page, message);
    await expect(page.getByRole("heading", { name: "Your ticket is ready" })).toBeVisible();
    await show(page).click();
    await expect(page.getByRole("checkbox")).toHaveCount(boxes);

    const line = ticket(page).getByText(/to order\. Good until/);
    await expect(orderButton(page)).toBeInViewport({ ratio: 1 });
    await expect(line).toBeInViewport({ ratio: 1 });

    // The last line above the button can be scrolled clear of it.
    const address = ticket(page).getByText("Deliver to");
    await page.getByRole("complementary", { name: "Your ticket" }).evaluate((sheet) => {
      sheet.scrollTop = sheet.scrollHeight;
    });
    const [above, first] = [await address.boundingBox(), await page.getByRole("checkbox").first().boundingBox()];
    // Clear of the fade over it as well.
    expect(above!.y + above!.height).toBeLessThanOrEqual(first!.y - 20);
    await expect(orderButton(page)).toBeInViewport({ ratio: 1 });
  });
}

test("the message box stays in view when the keyboard takes half the screen", async ({ page }) => {
  await openChat(page);
  await say(page, "hello");
  await expect(talk(page).getByText("I can help you").first()).toBeVisible();
  await page.setViewportSize({ width: 390, height: 430 });
  await expect(box(page)).toBeInViewport({ ratio: 1 });
  await expect(talk(page).getByText("I can help you").first()).toBeInViewport();
});

test("the newest message stays in view when the keyboard opens, unless the user scrolled up", async ({
  page,
}) => {
  await openChat(page);
  for (const words of ["hello", "and lunch", "or dinner"]) await say(page, words);
  await say(page, "a pav bhaji please");
  const newest = talk(page).getByText("Shall I place the order?").first();
  await expect(newest).toBeInViewport();
  const openKeyboard = () => page.setViewportSize({ width: 390, height: 430 });

  await openKeyboard();
  await expect(newest).toBeInViewport({ ratio: 0.9 });

  await page.setViewportSize({ width: 390, height: 844 });
  await talk(page).evaluate((box) => (box.scrollTop = 0));
  await page.waitForTimeout(100);
  await openKeyboard();
  await page.waitForTimeout(200);
  expect(await talk(page).evaluate((box) => box.scrollTop)).toBe(0);
  await expect(talk(page).getByText("You: hello")).toBeInViewport();
});

test("turning the phone sideways never locks the chat", async ({ page }) => {
  await getTicket(page);
  await show(page).tap();
  await page.setViewportSize({ width: 1024, height: 768 });
  await expect(box(page)).toBeVisible();
  await box(page).fill("still works");
});

test("New chat pressed while the sheet is still closing doesn't scroll the page away", async ({
  page,
}) => {
  await getTicket(page);
  await show(page).click();
  await orderButton(page).click();
  await expect(ticket(page).getByText(/^Order ORD-/)).toBeVisible();

  // No pause in between. The sheet takes 0.28 s to get out of the way of the button.
  await hide(page).click();
  await page.getByRole("button", { name: "New chat" }).click();

  await expect(talk(page)).toContainText("What are you hungry for?");
  await expect(page.getByRole("banner")).toBeInViewport({ ratio: 1 });
  await expect(box(page)).toBeInViewport({ ratio: 1 });
});
