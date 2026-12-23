import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

import { API } from "../playwright.config";
import { box, letTimePass, openChat, placeOrder, talk } from "./kitchen";
import { alert, signIn } from "./people";

const orders = (page: Page) => page.getByRole("main").getByRole("listitem");

test("someone without orders is pointed to the chat", async ({ page }) => {
  await signIn(page);
  await page.goto("/orders");
  await expect(page.getByText("No orders yet.")).toBeVisible();
  await page.getByRole("link", { name: "Tell Genie what you’re hungry for" }).click();
  await expect(box(page)).toBeVisible();
});

test("orders are listed newest first and follow the food by themselves", async ({ page }) => {
  await openChat(page);
  const first = await placeOrder(page);
  await letTimePass(page, first, 600);
  const second = await (async () => {
    await page.getByRole("button", { name: "New chat" }).click();
    await expect(talk(page).getByText("What are you hungry for?")).toBeVisible();
    return placeOrder(page);
  })();
  await page.getByRole("link", { name: "Orders" }).click();

  await expect(orders(page)).toHaveCount(2);
  const [latest, earlier] = [orders(page).nth(0), orders(page).nth(1)];
  await expect(latest).toContainText(second);
  await expect(latest).toContainText("Order placed, about 20 min");
  await expect(latest).toContainText("1 Pav Bhaji (Regular)");
  await expect(latest).toContainText("₹136");
  await expect(latest).toContainText("Delhi centre (test address), Delhi");
  await expect(earlier).toContainText(first);
  await expect(earlier).toContainText("Delivered");
  await expect(earlier.getByRole("button")).toBeHidden();

  await letTimePass(page, second, 132);
  await expect(latest).toContainText("On the way", { timeout: 8_000 });
  await expect(latest.getByRole("button")).toBeHidden();
});

test("an order can be cancelled from the list", async ({ page }) => {
  await openChat(page);
  await placeOrder(page);
  await page.getByRole("link", { name: "Orders" }).click();
  await orders(page).getByRole("button", { name: "Cancel order" }).dblclick();
  await expect(orders(page)).toContainText("Cancelled");
  await expect(orders(page).getByRole("button")).toBeHidden();
});

test("cancelling too late says so", async ({ page }) => {
  await openChat(page);
  const order = await placeOrder(page);
  await page.getByRole("link", { name: "Orders" }).click();
  await expect(orders(page).getByRole("button", { name: "Cancel order" })).toBeVisible();
  await letTimePass(page, order, 91);
  await orders(page).getByRole("button", { name: "Cancel order" }).click();
  await expect(orders(page)).toContainText("It’s too late to cancel.");
  await expect(orders(page)).toContainText("Being cooked");
});

test("a list that won't load can be tried again, and a failed refresh keeps it", async ({ page }) => {
  await openChat(page);
  await placeOrder(page);
  await page.route(`${API}/api/orders`, (route) => route.abort());
  await page.goto("/orders");
  await expect(alert(page)).toContainText("I can’t reach the kitchen right now");

  await page.unroute(`${API}/api/orders`);
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(orders(page)).toHaveCount(1);

  const failed = page.waitForEvent("requestfailed", (request) => request.url().endsWith("/orders"));
  await page.route(`${API}/api/orders`, (route) => route.abort());
  await failed;
  await expect(orders(page)).toHaveCount(1);
});

for (const width of [1440, 360]) {
  test(`the orders page is accessible and fits at ${width} px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    const id = "ORD-0123456789AB";
    const order = {
      restaurant_name: "The Very Long Named Kitchen of Old Delhi 45",
      lines: [{ name: "Hyderabadi Paneer Dum Biryani (Large)", quantity: 20, line_total: 272_000 }],
      total: 272_000,
      delivery_address: "Flat 12, Some Long Building Name, Barakhamba Road, Delhi",
      placed_at: new Date().toISOString(),
      minutes_remaining: 30,
    };
    await signIn(page);
    await page.route(`${API}/api/orders`, (route) =>
      route.fulfill({
        headers: { "Access-Control-Allow-Origin": "*" },
        json: [
          { ...order, order_id: id, status: "PLACED", cancellable: true },
          { ...order, order_id: `${id}2`, status: "CANCELLED", cancellable: false },
        ],
      }),
    );
    await page.goto("/orders");
    await expect(orders(page)).toHaveCount(2);
    await expect(orders(page).first()).toContainText("₹2,72,000");
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
    const scroll = await page.evaluate(() => document.documentElement.scrollWidth);
    expect(scroll).toBeLessThanOrEqual(width);
  });
}
