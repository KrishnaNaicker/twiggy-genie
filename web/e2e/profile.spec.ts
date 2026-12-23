import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

import { API } from "../playwright.config";
import { alert, call, newEmail, PASSWORD, signIn, storedToken } from "./people";

test("the profile can be changed and stays changed", async ({ page }) => {
  const token = await signIn(page, { allergens: ["peanut", "sesame"] });
  await page.goto("/profile");
  await expect(page.getByLabel("Peanuts", { exact: true })).toBeChecked();
  await expect(page.getByLabel("Anything else")).toHaveValue("sesame");

  await page.getByLabel("Jain").check();
  await page.getByLabel("Peanuts", { exact: true }).uncheck();
  await page.getByLabel("Tree nuts").check();
  await page.getByLabel("Anything else").fill("sesame, kiwi");
  await page.getByLabel("Budget for one order").fill("350");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText("Saved. If a ticket is waiting, Genie will check it again.")).toBeVisible();

  expect(await call(page.request, token, "/api/me")).toMatchObject({
    diet: "jain",
    allergens: ["tree_nut", "kiwi", "sesame"],
    budget: 350,
    city: "Delhi",
  });
  await page.reload();
  await expect(page.getByLabel("Jain")).toBeChecked();
  await expect(page.getByLabel("Tree nuts")).toBeChecked();
});

test("a new city asks for a new address", async ({ page }) => {
  const token = await signIn(page);
  await page.goto("/profile");
  const address = page.getByLabel("Address");
  await expect(address).toHaveValue("Delhi centre (test address)");

  await page.getByLabel("City").selectOption("Mumbai");
  await expect(address).toHaveValue("");
  await expect(address).toHaveAccessibleDescription("Add your address in Mumbai.");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(address).toBeFocused();
  expect((await call(page.request, token, "/api/me")).city).toBe("Delhi");

  await address.fill("7 Hill Road");
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(page.getByText("Saved.")).toBeVisible();
  expect(await call(page.request, token, "/api/me")).toMatchObject({
    city: "Mumbai",
    address: "7 Hill Road",
  });
});

test("a failed save keeps what was typed and can be tried again", async ({ page }) => {
  await signIn(page);
  await page.goto("/profile");
  await page.getByLabel("Budget for one order").fill("900");
  await page.route(`${API}/**`, (route) => route.abort());
  await page.getByRole("button", { name: "Save changes" }).click();
  await expect(alert(page)).toContainText("I can’t reach the kitchen");

  await page.unroute(`${API}/**`);
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByText("Saved.")).toBeVisible();
  await expect(page.getByLabel("Budget for one order")).toHaveValue("900");
});

test("a profile that won't load says so and can be tried again", async ({ page }) => {
  await signIn(page);
  await page.route(`${API}/api/me`, (route) => route.abort());
  await page.goto("/profile");
  await expect(alert(page)).toContainText("I can’t reach the kitchen");

  await page.unroute(`${API}/api/me`);
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByLabel("City")).toHaveValue("Delhi");
});

test("logging out ends the login on the server too", async ({ page, request }) => {
  const email = newEmail();
  const body = { name: "A", email, password: PASSWORD, diet: "veg", city: "Pune", address: "1 A" };
  const { token } = await (await request.post(`${API}/api/auth/signup`, { data: body })).json();
  await page.goto("/");
  await page.evaluate((value) => localStorage.setItem("genie.token", value), token);
  await page.goto("/profile");
  await expect(page.getByText(`Logged in as ${email}.`)).toBeVisible();

  const ended = page.waitForResponse(`${API}/api/auth/logout`);
  await page.getByRole("button", { name: "Log out" }).click();
  await ended;

  await expect(page).toHaveURL("/");
  expect(await storedToken(page)).toBeNull();
  const answer = await request.get(`${API}/api/me`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  expect(answer.status()).toBe(401);
});

test("leaving the demo keeps the account for the next click", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Try a demo profile" }).click();
  await expect(page).toHaveURL("/chat");
  const token = await storedToken(page);
  await page.getByRole("link", { name: "Profile" }).click();
  await page.getByRole("button", { name: "Leave the demo" }).click();
  await expect(page).toHaveURL("/");
  expect(await storedToken(page)).toBeNull();

  await page.getByRole("button", { name: "Try a demo profile" }).click();
  await expect(page).toHaveURL("/chat");
  expect(await storedToken(page)).toBe(token);
});

test("a login that ran out says so", async ({ page }) => {
  await page.goto("/");
  await page.evaluate(() => localStorage.setItem("genie.token", "tw_ended"));
  await page.goto("/profile");
  await expect(page).toHaveURL("/login");
  await expect(page.getByText("Your login ran out")).toBeVisible();
});

for (const width of [1440, 360]) {
  test(`the profile is accessible and fits at ${width} px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 740 });
    await signIn(page);
    await page.goto("/profile");
    await expect(page.getByLabel("City")).toHaveValue("Delhi");
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
    const scroll = await page.evaluate(() => document.documentElement.scrollWidth);
    expect(scroll).toBeLessThanOrEqual(width);
  });
}
