import { expect, test, type Page } from "@playwright/test";

import { pickVoice, sayAmounts, toSentences } from "../src/lib/readAloud";
import { box, openChat, orderButton, say, ticket } from "./kitchen";
import { fakeSpeech, hear } from "./voice";

const stop = (page: Page) => page.getByRole("button", { name: /^(Stop reading|Padhna band kijiye)$/ });
const said = async (page: Page) =>
  (await page.evaluate(() => window.said)).map(({ text }) => text).join(" ");

/** Speak a message and send it. The scripted Genie knows each one by its words. */
async function speak(page: Page, words: string) {
  const send = page.getByRole("button", { name: "Send" });
  await expect(send).toHaveAttribute("aria-disabled", "false");
  await page.getByRole("button", { name: /^(Speak|Boliye)$/ }).click();
  await hear(page, words);
  await send.click();
}

test("amounts are said as rupees", () => {
  expect(sayAmounts("₹272")).toBe("272 rupees");
  expect(sayAmounts("That's ₹2,720, about ₹ 1,00,000.")).toBe(
    "That's 2720 rupees, about 100000 rupees.",
  );
  expect(sayAmounts("₹1 or ₹99.50 (₹5)")).toBe("1 rupee or 99.50 rupees (5 rupees)");
});

test("a reply is cut into sentences, without its formatting", () => {
  expect(toSentences("**Two** fit, rated 4.7.\n\n- Idli: ₹184\n- Dosa\n\nWhich one?")).toEqual([
    "Two fit, rated 4.7.",
    "Idli: 184 rupees",
    "Dosa",
    "Which one?",
  ]);
});

test("an Indian English voice comes first, in both ways of writing it", () => {
  const voices = ["en-US", "hi-IN", "en_IN"].map((lang) => ({ lang })) as SpeechSynthesisVoice[];
  expect(pickVoice("Shall I?", voices).voice?.lang).toBe("en_IN");
  expect(pickVoice("Shall I?", voices.slice(0, 2))).toEqual({ lang: "en-IN", voice: undefined });
  // An English voice would skip the one word that matters.
  expect(pickVoice("Confirm nahi hai: सिंघाड़ा.", voices).voice?.lang).toBe("hi-IN");
});

test("a spoken order gets its total, what isn't confirmed, and the question read out", async ({
  page,
}) => {
  await fakeSpeech(page);
  await openChat(page, { allergens: ["sesame"], budget: 100 });
  await speak(page, "a pav bhaji please");
  await expect(orderButton(page)).toBeVisible();
  await expect(stop(page)).toBeVisible();

  const heard = await said(page);
  for (const part of [
    "1 Pav Bhaji (Regular) from Chaat Corner 45. That's 136 rupees",
    "This is 36 rupees over your 100 rupees budget.",
    "Not confirmed: sesame. The menu doesn't say.",
    "Shall I place the order?",
  ]) {
    expect(heard).toContain(part);
  }
  expect(heard).not.toContain("₹");
  const voices = await page.evaluate(() => window.said.map(({ voice }) => voice));
  expect(new Set(voices)).toEqual(new Set(["en-IN"]));

  // The second question is read out too.
  await speak(page, "yes");
  await expect.poll(() => said(page)).toContain("Place it for 136 rupees anyway?");
  expect(await said(page)).toContain("I can't confirm it's free of sesame");
  await page.evaluate(() => window.finishSaying());
  await expect(stop(page)).toBeHidden();
});

test("a Hinglish ticket is read out whole as well", async ({ page }) => {
  await fakeSpeech(page);
  await openChat(page, { allergens: ["sesame"] });
  await speak(page, "mujhe pav bhaji chahiye");
  await expect.poll(() => said(page)).toContain("Order kar doon?");
  expect(await said(page)).toContain("Total 136 rupees");
  expect(await said(page)).toContain("Confirm nahi hai: sesame.");
});

test("typed messages and buttons stay silent", async ({ page }) => {
  await fakeSpeech(page);
  await openChat(page, { allergens: [] });
  await say(page, "a pav bhaji please");
  await expect(orderButton(page)).toBeEnabled();
  expect(await said(page)).toBe("");

  await speak(page, "Add their pani puri too.");
  await expect.poll(() => said(page)).toContain("272 rupees");
  await orderButton(page).click();
  await expect(ticket(page).getByText(/^Order ORD-/)).toBeVisible();
  expect(await said(page)).not.toContain("Order placed.");
});

test("a message that was spoken and then rewritten by hand is still read out", async ({ page }) => {
  await fakeSpeech(page);
  await openChat(page);
  await page.getByRole("button", { name: "Speak" }).click();
  await hear(page, "a pav bhaji cheese");
  await expect(box(page)).toHaveValue("a pav bhaji cheese");
  await box(page).press("End");
  for (let i = 0; i < "cheese".length; i++) await box(page).press("Backspace");
  await box(page).pressSequentially("please");
  await box(page).press("Enter");
  await expect.poll(() => said(page)).toContain("Shall I place the order?");
});

test("reading stops on request, for a new message, and before Genie listens", async ({ page }) => {
  await fakeSpeech(page);
  await openChat(page, { allergens: [] });
  const queued = () => page.evaluate(() => window.queue.length);

  await speak(page, "a pav bhaji please");
  await stop(page).click();
  await expect(stop(page)).toBeHidden();
  expect(await queued()).toBe(0);

  await speak(page, "Add their pani puri too.");
  await expect(stop(page)).toBeVisible();
  await page.getByRole("button", { name: "Speak" }).click();
  // Otherwise the microphone could hear "Shall I place the order?" from the loudspeaker.
  expect(await queued()).toBe(0);
  await expect(stop(page)).toBeHidden();
});

test("a browser without a voice still answers", async ({ page }) => {
  await fakeSpeech(page, { voices: [] });
  await openChat(page);
  await speak(page, "a pav bhaji please");
  await expect(orderButton(page)).toBeVisible();
});
