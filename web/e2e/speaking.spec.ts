import { expect, test } from "@playwright/test";

import { box, countOrders, openChat, orderButton, say, talk, ticket } from "./kitchen";
import { fakeSpeech, hear } from "./voice";

const mic = "Speak";

test("spoken words are shown first, can be fixed, and wait for Send", async ({ page }) => {
  await fakeSpeech(page);
  await openChat(page);

  await page.getByRole("button", { name: mic }).click();
  await expect(box(page)).toHaveAttribute("placeholder", "Listening");
  await expect(page.getByText("may send it to its maker")).toBeVisible();
  await hear(page, "a pav", false);
  await expect(box(page)).toHaveValue("a pav");
  await hear(page, "a pav bhaji cheese");
  await expect(box(page)).toHaveValue("a pav bhaji cheese");
  await expect(page.getByRole("button", { name: mic })).toBeVisible();
  // Nothing was sent.
  await expect(talk(page)).toContainText("What are you hungry for?");

  await box(page).fill("a pav bhaji please");
  await box(page).press("Enter");
  await expect(orderButton(page)).toBeVisible();
});

test("a spoken yes is only words until it is sent, and has no shortcut", async ({ page }) => {
  await fakeSpeech(page);
  const token = await openChat(page, { allergens: [] });
  await say(page, "a pav bhaji please");
  await expect(orderButton(page)).toBeEnabled();

  for (const no of ["हाँ लेकिन रुको", "अभी नहीं", "मत करो"]) {
    await page.getByRole("button", { name: /^(Speak|Boliye)$/ }).click();
    await hear(page, no);
    await page.getByRole("button", { name: "Send" }).click();
    await expect(talk(page)).toContainText(no);
    await expect(page.getByRole("button", { name: "Send" })).toHaveAttribute("aria-disabled", "false");
    expect(await countOrders(page, token)).toBe(0);
  }

  await say(page, "a pav bhaji please");
  await expect(ticket(page)).toContainText("₹272");
  await expect(page.getByRole("button", { name: "Send" })).toHaveAttribute("aria-disabled", "false");
  await page.getByRole("button", { name: /^(Speak|Boliye)$/ }).click();
  await hear(page, "हाँ");
  await expect(box(page)).toHaveValue("हाँ");
  expect(await countOrders(page, token)).toBe(0);
  await page.getByRole("button", { name: "Send" }).click();
  await expect(ticket(page).getByText(/^Order ORD-/)).toBeVisible();
  expect(await countOrders(page, token)).toBe(1);
});

test("typing stops the microphone, so a late word can't undo a correction", async ({ page }) => {
  await fakeSpeech(page);
  await openChat(page);
  await box(page).fill("please,");
  await page.getByRole("button", { name: mic }).click();
  await hear(page, "no peanuts", false);
  await expect(box(page)).toHaveValue("please, no peanuts");

  await box(page).fill("please, no nuts");
  await hear(page, "no peanuts at all");
  await expect(box(page)).toHaveValue("please, no nuts");
  await expect(page.getByRole("button", { name: mic })).toBeVisible();
});

test("the language is chosen by the user and remembered", async ({ page }) => {
  await fakeSpeech(page);
  await openChat(page);
  const languages = page.getByRole("group", { name: "Language you speak" });
  await expect(languages.getByRole("button", { name: "English" })).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: mic }).click();
  expect(await page.evaluate(() => window.micLanguage)).toBe("en-IN");
  await hear(page, "hello");

  await languages.getByRole("button", { name: "हिन्दी" }).click();
  await page.reload();
  await page.getByRole("button", { name: mic }).click();
  expect(await page.evaluate(() => window.micLanguage)).toBe("hi-IN");
});

test("a browser without speech has no microphone button", async ({ page }) => {
  await page.addInitScript(() => {
    Object.assign(window, { SpeechRecognition: undefined, webkitSpeechRecognition: undefined });
  });
  await openChat(page);
  await expect(page.getByRole("button", { name: mic })).toBeHidden();
  await expect(page.getByRole("button", { name: "हिन्दी" })).toBeHidden();
  await expect(page.getByRole("button", { name: "Send" })).toBeVisible();
});

test("a refused microphone says so, and one that can't work goes away", async ({ page }) => {
  await fakeSpeech(page);
  await openChat(page);
  await page.getByRole("button", { name: mic }).click();
  await page.evaluate(() => window.failMic("not-allowed"));
  await expect(page.locator("p:visible", { hasText: "I can’t use the microphone." }).first()).toBeVisible();

  await page.getByRole("button", { name: mic }).click();
  await page.evaluate(() => window.failMic("network"));
  await expect(page.getByRole("button", { name: mic })).toBeHidden();
  await say(page, "a pav bhaji please");
  await expect(orderButton(page)).toBeVisible();
});

test("only this site may use the microphone", async ({ page }) => {
  const response = await page.goto("/chat");
  expect(response!.headers()["permissions-policy"]).toBe(
    "camera=(), geolocation=(), microphone=(self)",
  );
});
