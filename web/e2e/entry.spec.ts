import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

import { API } from "../playwright.config";
import { changeProfile, say } from "./kitchen";
import { alert, call, newEmail, PASSWORD, storedToken } from "./people";

const demo = (page: Page) => page.getByRole("button", { name: "Try a demo profile" });

test("one click opens the demo account, and it says so", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("No real food arrives")).toBeVisible();
  await demo(page).click();

  await expect(page).toHaveURL("/chat");
  await expect(page.getByText("Demo account")).toBeVisible();
  const profile = await call(page.request, (await storedToken(page))!, "/api/me");
  expect(profile).toMatchObject({
    diet: "veg",
    allergens: ["peanut", "sesame"],
    budget: 500,
    city: "Delhi",
  });
});

test("the welcome page shows whose Genie it is and an example of a ticket", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle("Genie by Twiggy");
  await expect(page.getByRole("banner")).toHaveText("Genieby Twiggy");
  const example = page.getByRole("figure", { name: "Example ticket" });
  await expect(example).toBeVisible();
  await expect(example.getByText("Under ₹300")).toBeVisible();
});

test("the next click reuses the demo account", async ({ page }) => {
  let created = 0;
  page.on("request", (request) => {
    if (request.url().endsWith("/api/eval/token") && request.method() === "POST") created++;
  });
  await page.goto("/");
  await demo(page).dblclick();
  await expect(page).toHaveURL("/chat");
  const first = await storedToken(page);

  await page.goto("/");
  await demo(page).click();
  await expect(page).toHaveURL("/chat");

  expect(await storedToken(page)).toBe(first);
  expect(created).toBe(1);
});

test("the demo button always gives the profile written on it, in a new chat", async ({ page }) => {
  await page.goto("/");
  await demo(page).click();
  await expect(page.getByText("What are you hungry for?").first()).toBeVisible();
  const token = (await storedToken(page))!;
  const asCreated = await call(page.request, token, "/api/me");
  const chat = await page.evaluate(() => localStorage.getItem("genie.chat"));
  await changeProfile(page, token, {
    diet: "nonveg",
    allergens: ["egg"],
    city: "Mumbai",
    address: "7 Hill Road",
    budget: 9000,
  });

  await page.goto("/");
  await demo(page).click();
  await expect(page).toHaveURL("/chat");
  await expect(page.getByText("What are you hungry for?").first()).toBeVisible();

  expect(await storedToken(page)).toBe(token);
  expect(await call(page.request, token, "/api/me")).toEqual(asCreated);
  expect(asCreated).toMatchObject({ address: "Delhi centre (test address)", city: "Delhi" });
  await expect
    .poll(() => page.evaluate(() => localStorage.getItem("genie.chat")))
    .not.toBe(chat);
});

async function leaveDishInDemo(page: Page): Promise<string> {
  await page.goto("/");
  await demo(page).click();
  await say(page, "a pav bhaji please");
  await expect(page.getByRole("heading", { name: "Your ticket is ready" })).toBeVisible();
  const token = (await storedToken(page))!;
  expect((await call(page.request, token, "/api/cart")).lines).toHaveLength(1);
  await page.goto("/");
  return token;
}

test("the demo empties its cart and keeps its account", async ({ page }) => {
  const token = await leaveDishInDemo(page);
  await demo(page).click();

  await expect(page.getByText("Delivering to Delhi. Veg, no peanuts or sesame.")).toBeVisible();
  await expect(page.getByText("Dishes show up here as Genie adds them.")).toBeVisible();
  expect(await storedToken(page)).toBe(token);
  expect((await call(page.request, token, "/api/cart")).lines).toEqual([]);
});

test("if the cart can't be emptied, the demo still starts with an empty one", async ({ page }) => {
  const token = await leaveDishInDemo(page);
  await page.route(`${API}/api/cart/items/*`, (route) => route.abort());
  await demo(page).click();
  await expect(page.getByText("Dishes show up here as Genie adds them.")).toBeVisible();
  expect(await storedToken(page)).not.toBe(token);
});

test("a demo account that stopped working is replaced", async ({ page }) => {
  await page.goto("/");
  await page.evaluate(() => localStorage.setItem("genie.demo", "tw_expired"));
  await demo(page).click();

  await expect(page).toHaveURL("/chat");
  expect(await storedToken(page)).not.toBe("tw_expired");
});

test("a server that is down doesn't cost the demo account", async ({ page }) => {
  await page.goto("/");
  await demo(page).click();
  await expect(page).toHaveURL("/chat");
  const first = await storedToken(page);

  await page.goto("/");
  await page.route(`${API}/**`, (route) => route.abort());
  await demo(page).click();
  await expect(alert(page)).toContainText("I can’t reach the kitchen right now");

  await page.unroute(`${API}/**`);
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page).toHaveURL("/chat");
  expect(await storedToken(page)).toBe(first);
});

test("a slow server is explained", async ({ page }) => {
  await page.clock.install();
  await page.goto("/");
  await page.route(`${API}/api/**`, () => {});
  await demo(page).click();
  await page.clock.runFor(5_000);
  await expect(page.getByText("The kitchen is waking up")).toBeVisible();

  await page.clock.runFor(75_000);
  await expect(alert(page)).toBeVisible();
});

test("someone can sign up with the keyboard and log in again", async ({ page }) => {
  const email = newEmail();
  await page.goto("/signup");
  await page.getByLabel("Name").focus();
  await page.keyboard.type("Asha");
  await page.keyboard.press("Tab");
  await page.keyboard.type(email);
  await page.keyboard.press("Tab");
  await page.keyboard.type(PASSWORD);
  await page.keyboard.press("Tab");
  await page.keyboard.press("ArrowRight");
  await expect(page.getByLabel("Jain")).toBeChecked();
  await page.keyboard.press("Tab");
  await page.keyboard.press("Space");
  await expect(page.getByLabel("Dairy")).toBeChecked();
  await page.getByLabel("Anything else").fill("kiwi, mustard");
  await page.getByLabel("Budget for one order").fill("800");
  await page.getByLabel("City").selectOption("Pune");
  await page.getByLabel("Address").fill("4 FC Road");
  await page.keyboard.press("Enter");

  await expect(page).toHaveURL("/chat");
  await expect(page.getByText("Demo account")).toBeHidden();
  expect(await call(page.request, (await storedToken(page))!, "/api/me")).toEqual({
    name: "Asha",
    email,
    diet: "jain",
    allergens: ["dairy", "kiwi", "mustard"],
    budget: 800,
    city: "Pune",
    address: "4 FC Road",
  });

  await page.evaluate(() => localStorage.clear());
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill("wrong password");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(alert(page)).toContainText("Email or password is incorrect.");
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page).toHaveURL("/chat");
});

test("a taken email is marked on its field", async ({ page, request }) => {
  const email = newEmail();
  const body = { name: "A", email, password: PASSWORD, diet: "veg", city: "Pune", address: "1 A" };
  expect((await request.post(`${API}/api/auth/signup`, { data: body })).status()).toBe(201);
  await page.goto("/signup");
  await page.getByLabel("Name").fill("Asha");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByLabel("City").selectOption("Pune");
  await page.getByLabel("Address").fill("4 FC Road");
  await page.getByRole("button", { name: "Sign up" }).click();

  await expect(page.getByLabel("Email")).toHaveAccessibleDescription(
    "This email already has an account. Log in instead.",
  );
});

test("pages for signed-in people send everyone else to the start", async ({ page }) => {
  await page.goto("/chat");
  await expect(page).toHaveURL("/");
});

test("only pages that ask about food mention these details", async ({ page }) => {
  const line = page.getByText("Genie checks every dish against these details");
  await page.goto("/signup");
  await expect(line).toBeVisible();
  for (const path of ["/login", "/nowhere"]) {
    await page.goto(path);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(line).toBeHidden();
  }
});

for (const path of ["/", "/signup", "/login", "/nowhere"]) {
  for (const width of [1440, 360]) {
    test(`${path} is accessible and fits at ${width} px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 740 });
      await page.goto(path);
      await page.evaluate(() => document.fonts.ready);
      expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
      const scroll = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(scroll).toBeLessThanOrEqual(width);
    });
  }
}
