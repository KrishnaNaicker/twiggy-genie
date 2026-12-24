import { expect, test } from "@playwright/test";

import { changeProfile, countOrders, openChat, orderButton, say, talk, ticket } from "./kitchen";

const DEMO = { allergens: ["peanut", "sesame"] };

test("a chat in Hinglish has its whole ticket in Hinglish", async ({ page }) => {
  const token = await openChat(page, DEMO);
  await say(page, "mujhe pav bhaji chahiye");

  await expect(page.getByRole("heading", { name: "Ticket taiyaar hai" })).toBeVisible();
  await expect(talk(page)).toContainText("Confirm nahi hai: sesame.");
  await expect(talk(page)).toContainText("Order kar doon?");
  const order = ticket(page);
  await expect(order.getByRole("list", { name: "Check ho gaya" })).toContainText(
    "Bina peanutMenu ke hisaab se nahi hai",
  );
  await expect(order).toContainText("Confirm nahiBina sesame. Menu mein nahi likha.");
  await expect(order).toContainText("Order ke liye box tick kijiye. Yeh ticket");
  for (const english of ["Total, no added", "Arrives", "Deliver to", "Spice", "good until"]) {
    await expect(order).not.toContainText(english);
  }

  await order.getByRole("checkbox", { name: "Mujhe pata hai, sesame confirm nahi hai" }).check();
  await order.getByRole("button", { name: "₹136 ka order kijiye" }).click();
  await expect(page.getByRole("heading", { name: "Order ho gaya" })).toBeVisible();
  await expect(talk(page)).toContainText("Ticket par order button dabaya.");
  await expect(order.getByRole("button", { name: "Order cancel kijiye" })).toBeVisible();
  expect(await countOrders(page, token)).toBe(1);
});

test("the language stays after haan and after a reload, and English brings English back", async ({
  page,
}) => {
  await openChat(page, { allergens: [], budget: 5000 });
  await say(page, "bees pav bhaji chahiye");
  const box = ticket(page).getByRole("checkbox");
  await expect(box).toHaveAccessibleName("₹2,000 se upar hai, phir bhi ₹2,720 theek hai");

  await say(page, "haan");
  await expect(talk(page)).toContainText("Phir bhi ₹2,720 mein order kar doon?");
  await page.reload();
  await expect(box).toHaveAccessibleName("₹2,000 se upar hai, phir bhi ₹2,720 theek hai");

  await say(page, "a pav bhaji please, I want one more");
  await expect(page.getByRole("heading", { name: "Your ticket is ready" })).toBeVisible();
});

test("a dish that no longer fits is explained in Hinglish", async ({ page }) => {
  const token = await openChat(page, { diet: "nonveg", city: "Hyderabad", allergens: [] });
  await say(page, "mujhe chicken biryani chahiye");
  await expect(ticket(page).getByRole("button", { name: "₹286 ka order kijiye" })).toBeVisible();

  await changeProfile(page, token, { diet: "veg" });
  await page.reload();

  await expect(page.getByRole("heading", { name: "Ek dish match nahi karti" })).toBeVisible();
  await expect(ticket(page)).toContainText("Yeh non-veg hai, veg diet mein nahi chalegi.");
  await expect(ticket(page).getByRole("button", { name: "Genie se badalwaiye" })).toBeVisible();
});

test("Hindi script gets Hinglish, and its allergy is kept", async ({ page }) => {
  await openChat(page, { allergens: [] });
  await say(page, "मूंगफली नहीं");
  await expect(ticket(page).getByRole("list", { name: "Abhi check nahi hua" })).toHaveText(
    "Bina peanutAbhi check nahi hua",
  );
  await expect(orderButton(page)).toBeHidden();
});
