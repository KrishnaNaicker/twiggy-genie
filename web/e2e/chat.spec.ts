import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

import { API } from "../playwright.config";
import { box, countOrders, openChat, orderButton, say, talk, ticket } from "./kitchen";
import { alert, call, signIn } from "./people";

test("a reply streams in under the kitchen steps", async ({ page }) => {
  await signIn(page);
  await page.goto("/chat");
  await expect(page.getByText("What are you hungry for?")).toHaveCount(1);
  // Which example it is goes by the time of day. See examples.spec.ts.
  await expect(box(page)).toHaveAttribute("placeholder", /^Something \w+ under ₹\d+$/);
  await say(page, "Something spicy under ₹300, here in 30 minutes. I’m veg, no peanuts.");

  const looked = talk(page).getByText(/^Looked at \d+ places in Delhi that fit$/);
  await expect(looked).toBeVisible();
  await expect(talk(page).getByText("Read the menu at Chaat Corner 45")).toBeVisible();
  await expect(talk(page).getByText("Added Pav Bhaji (Regular)")).toBeVisible();
  await expect(talk(page).getByText("add_to_cart")).toBeVisible();
  await expect(talk(page).getByText("there's room for one more dish.").first()).toBeVisible();
  await expect(box(page)).toHaveAttribute("placeholder", "Change a dish or ask a question");
  await expect(box(page)).toBeFocused();

  // Closed, the list says the most useful thing that happened and not just the last.
  await talk(page).getByText("3 kitchen steps").click();
  await expect(talk(page).getByText("Added Pav Bhaji (Regular)")).toBeHidden();
  await expect(looked.first()).toBeVisible();
});

test("a reload brings the whole chat back", async ({ page }) => {
  await signIn(page);
  await page.goto("/chat");
  await say(page, "a pav bhaji please");
  await expect(talk(page).getByText("Shall I place the order?").first()).toBeVisible();
  const before = await talk(page).innerText();

  await page.reload();

  await expect(talk(page).getByText("Shall I place the order?").first()).toBeVisible();
  expect(await talk(page).innerText()).toBe(before);
  await expect(talk(page).getByText("preview_order")).toBeVisible();
});

test("Genie asks one question and waits for the answer", async ({ page }) => {
  await signIn(page);
  await page.goto("/chat");
  await say(page, "surprise me");
  await expect(talk(page).getByText("Sweet or spicy?").first()).toBeVisible();
  await expect(box(page)).toHaveAttribute("placeholder", "Your answer");
});

test("a reload in the middle of a reply offers to try again", async ({ page }) => {
  const token = await signIn(page);
  await page.goto("/chat");
  await say(page, "take your time");
  await expect(talk(page).getByText("Let me see")).toBeVisible();

  await page.reload();

  await expect(alert(page)).toContainText("Genie was cut off before finishing this.");
  await expect(talk(page).getByText("Added Pav Bhaji (Regular)")).toBeVisible();
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(talk(page).getByText("Let me see")).toBeVisible();
  await expect(talk(page).getByText("take your time")).toHaveCount(1);
  // The model adds the dish again on every try, but it is only in the cart once.
  await expect(talk(page).getByText("Pav Bhaji (Regular) was already added")).toBeVisible();
  expect((await call(page.request, token, "/api/cart")).total).toBe(136);
});

test("a failed reply is taken off the screen and can be tried again", async ({ page }) => {
  await signIn(page);
  await page.goto("/chat");
  await say(page, "break down");
  await expect(alert(page)).toContainText("I lost my train of thought. Your cart is safe");
  await expect(talk(page).getByText("I was about to")).toBeHidden();
  await expect(page.getByRole("button", { name: "Try again" })).toBeVisible();

  await say(page, "hello");
  await expect(talk(page).getByText("I can help you find something to eat.").first()).toBeVisible();
  await expect(alert(page)).toBeHidden();
});

test("the ticket can still be ordered while Genie's chat is resting", async ({ page }) => {
  const token = await openChat(page);
  await say(page, "a pav bhaji please");
  await expect(orderButton(page)).toBeVisible();

  await say(page, "what else is good?");
  await expect(alert(page)).toContainText("Genie's chat is resting right now. Your cart is safe");
  await expect(alert(page)).toContainText("the order button on your ticket still works");
  await expect(talk(page)).not.toContainText("train of thought");
  await expect(page.getByRole("button", { name: "Try again" })).toBeHidden();

  await orderButton(page).click();
  await expect(ticket(page).getByText(/^Order ORD-/)).toBeVisible();
  expect(await countOrders(page, token)).toBe(1);
});

test("a message that never arrived is kept, and sent once on request", async ({ page }) => {
  const token = await signIn(page);
  await page.goto("/chat");
  await expect(box(page)).toBeVisible();
  await page.route(`${API}/**`, (route) => route.abort());
  await say(page, "hello");
  await expect(alert(page)).toContainText("I can’t reach the kitchen right now");
  await expect(talk(page).getByText("hello")).toBeVisible();

  await page.unroute(`${API}/**`);
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(talk(page).getByText("I can help you find something to eat.").first()).toBeVisible();
  const id = await page.evaluate(() => localStorage.getItem("genie.chat"));
  const saved = await call(page.request, token, `/api/genie/conversations/${id}`);
  expect(saved.messages).toHaveLength(2);
});

test("a reply that arrived although the connection dropped isn't asked for twice", async ({ page }) => {
  await signIn(page);
  await page.goto("/chat");
  let sent = 0;
  await page.route(`${API}/**/messages`, async (route) => {
    if (route.request().method() === "POST") {
      sent++;
      await route.fetch();
    }
    await route.abort();
  });
  await say(page, "hello");

  await expect(talk(page).getByText("I can help you find something to eat.").first()).toBeVisible();
  await expect(alert(page)).toBeHidden();
  expect(sent).toBe(1);
});

test("a chat that won't open says so and can be tried again", async ({ page }) => {
  await signIn(page);
  await page.route(`${API}/**`, (route) => route.abort());
  await page.goto("/chat");
  await expect(alert(page)).toContainText("I can’t reach the kitchen right now");

  await page.unroute(`${API}/**`);
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(talk(page).getByText("What are you hungry for?")).toBeVisible();
});

test("a slow server is explained while the chat opens", async ({ page }) => {
  await page.clock.install();
  await signIn(page);
  await page.route(`${API}/**`, () => {});
  await page.goto("/chat");
  await expect(page.getByText("Opening your chat")).toBeVisible();
  await page.clock.runFor(5_000);
  await expect(page.getByText("The kitchen is waking up")).toBeVisible();
  await page.clock.runFor(75_000);
  await expect(alert(page)).toContainText("I can’t reach the kitchen right now");
});

test("a full chat offers a new one", async ({ page }) => {
  await signIn(page);
  await page.goto("/chat");
  const message = "This chat has got long. Start a new one, and your cart comes along.";
  await page.route(`${API}/**/messages`, (route) =>
    route.fulfill({
      status: 409,
      headers: { "Access-Control-Allow-Origin": "*" },
      json: { code: "CHAT_FULL", message, details: {} },
    }),
  );
  await say(page, "one more");
  await expect(alert(page)).toContainText(message);
  await page.getByRole("button", { name: "Start a new chat" }).click();
  await expect(talk(page).getByText("What are you hungry for?")).toBeVisible();
});

test("a new chat starts empty and keeps the cart", async ({ page }) => {
  const token = await signIn(page);
  await page.goto("/chat");
  await say(page, "a pav bhaji please");
  await expect(talk(page).getByText("Shall I place the order?").first()).toBeVisible();
  await page.getByRole("button", { name: "New chat" }).click();

  await expect(talk(page).getByText("What are you hungry for?")).toBeVisible();
  await expect(page.getByRole("button", { name: "New chat" })).toBeHidden();
  expect((await call(page.request, token, "/api/cart")).total).toBe(136);
});

test("the chat has no scroll bar, fades at the top, and still scrolls every way", async ({ page }) => {
  await openChat(page);
  await say(page, "show me some paneer dishes");
  await expect(talk(page).getByText("Which one sounds good?").first()).toBeVisible();
  await say(page, "show me some paneer dishes");
  await expect(talk(page).getByText("Which one sounds good?")).toHaveCount(3);

  const look = await talk(page).evaluate((box) => ({
    barWidth: (box as HTMLElement).offsetWidth - box.clientWidth,
    scrollbar: getComputedStyle(box).scrollbarWidth,
    webkitBar: getComputedStyle(box, "::-webkit-scrollbar").display,
    fade: getComputedStyle(box, "::before").backgroundImage,
    canScroll: box.scrollHeight > box.clientHeight,
  }));
  expect(look).toMatchObject({ barWidth: 0, scrollbar: "none", webkitBar: "none", canScroll: true });
  expect(look.fade).toContain("linear-gradient");

  const top = () => talk(page).evaluate((box) => box.scrollTop);
  const end = await top();
  await talk(page).hover();
  await page.mouse.wheel(0, -200);
  await expect.poll(top).toBeLessThan(end);
  const afterWheel = await top();
  await talk(page).focus();
  await page.keyboard.press("PageUp");
  await expect.poll(top).toBeLessThan(afterWheel);
  await page.keyboard.press("End");
  await expect.poll(top).toBe(end);
});

for (const [profile, line] of [
  [{ allergens: ["peanut", "sesame"] }, "Delivering to Delhi. Veg, no peanuts or sesame."],
  [{ diet: "nonveg", allergens: [], city: "Pune" }, "Delivering to Pune. Non-veg."],
  [
    { diet: "jain", allergens: ["egg", "tree nuts", "kiwi"] },
    "Delivering to Delhi. Jain, no eggs, tree nuts or kiwi.",
  ],
] as const) {
  test(`a new chat says which profile it uses: ${line}`, async ({ page }) => {
    await openChat(page, profile);
    await expect(talk(page).getByText(line)).toBeVisible();
    await say(page, "hello");
    await expect(talk(page).getByText("I can help you").first()).toBeVisible();
    await expect(talk(page).getByText(line)).toBeHidden();
  });
}

test("the profile line leads to the profile and follows its changes", async ({ page }) => {
  await openChat(page);
  await talk(page).getByRole("link", { name: "Change" }).click();
  await page.getByLabel("Anything else").fill("sesame");
  await page.getByRole("button", { name: "Save changes" }).click();
  await page.getByRole("link", { name: "Back to the chat" }).click();
  await expect(talk(page).getByText("Delivering to Delhi. Veg, no peanuts or sesame.")).toBeVisible();
});

test("a list of dishes is laid out like a menu, live and in the saved chat", async ({ page }) => {
  await openChat(page);
  // Keep every sign that shows for even a moment while the reply streams in.
  await page.evaluate(() => {
    const seen: string[] = [];
    Object.assign(window, { seen });
    new MutationObserver(() => {
      const text = document.querySelector<HTMLElement>("[role=region]")?.innerText ?? "";
      if (/[*#_]{1,}(?!restaurants)/.test(text)) seen.push(text.slice(-80));
    }).observe(document.body, { childList: true, subtree: true, characterData: true });
  });
  await say(page, "show me some paneer dishes");
  await expect(talk(page).getByText("Which one sounds good?").first()).toBeVisible();
  expect(await page.evaluate(() => (window as unknown as { seen: string[] }).seen)).toEqual([]);

  for (const when of ["live", "saved"]) {
    if (when === "saved") await page.reload();
    const places = talk(page).locator("ol > li");
    await expect(places).toHaveCount(3);
    await expect(places.first().locator("strong")).toHaveText("Dragon Express 9");
    await expect(places.first().getByRole("listitem")).toHaveText([
      "Paneer Butter Masala (Combo) ₹341spice 2 of 5",
      "Kadai Paneer (Combo) ₹409spice 4 of 5",
    ]);
    // Prices line up at the right.
    const rights = await talk(page)
      .getByText(/^₹[\d,]+$/)
      .evaluateAll((prices) => prices.map((price) => Math.round(price.getBoundingClientRect().right)));
    expect(new Set(rights).size).toBe(1);
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  }
});

test("what Genie says is shown as text and never as HTML", async ({ page }) => {
  await signIn(page);
  await page.goto("/chat");
  const reply = `<img src=x onerror="window.injected=true"> <b>hi</b> [menu](https://evil.example) ![x](https://evil.example/a.png)`;
  await page.route(`${API}/**/messages`, (route) =>
    route.fulfill({
      headers: { "Access-Control-Allow-Origin": "*", "Content-Type": "text/event-stream" },
      body:
        `event: text\ndata: ${JSON.stringify({ text: reply })}\n\n` +
        `event: done\ndata: {"reason":"answered"}\n\n`,
    }),
  );
  await say(page, "hello");
  await expect(talk(page).getByText("<b>hi</b> [menu](https://evil.example)").first()).toBeVisible();
  await expect(talk(page).locator("a, img")).toHaveCount(0);
  expect(await page.evaluate(() => "injected" in window)).toBe(false);
});

for (const width of [1440, 360]) {
  test(`the chat is accessible and fits at ${width} px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 740 });
    await signIn(page);
    await page.goto("/chat");
    await say(page, "add a chicken roll");
    await expect(talk(page).getByText("That one has chicken").first()).toBeVisible();
    await expect(talk(page).getByText("Doesn't fit your diet, so it stays out")).toBeVisible();
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
    const scroll = await page.evaluate(() => document.documentElement.scrollWidth);
    expect(scroll).toBeLessThanOrEqual(width);
  });
}
