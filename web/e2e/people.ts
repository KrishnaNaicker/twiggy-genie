import { randomUUID } from "node:crypto";

import { expect, type APIRequestContext, type Page } from "@playwright/test";

import { API } from "../playwright.config";

export const PASSWORD = "correct horse battery";

export const newEmail = () => `${randomUUID()}@example.com`;

/** Sign in with a new account, without going through the pages. */
export async function signIn(page: Page, profile: Record<string, unknown> = {}): Promise<string> {
  const response = await page.request.post(`${API}/api/eval/token`, {
    data: { diet: "veg", allergens: ["peanut"], city: "Delhi", budget: 500, ...profile },
  });
  const { token } = await response.json();
  await page.addInitScript((value) => {
    if (sessionStorage.getItem("signed-in")) return;
    sessionStorage.setItem("signed-in", "yes");
    localStorage.setItem("genie.token", value);
  }, token);
  return token;
}

export async function call(request: APIRequestContext, token: string, path: string) {
  const response = await request.get(API + path, {
    headers: { Authorization: `Bearer ${token}` },
  });
  expect(response.ok()).toBe(true);
  return response.json();
}

export const storedToken = (page: Page) =>
  page.evaluate(() => localStorage.getItem("genie.token"));

/** The message about what went wrong. Next.js keeps an empty alert of its own on every page. */
export const alert = (page: Page) => page.getByRole("alert").filter({ hasText: /\S/ });
