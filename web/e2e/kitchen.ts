import { expect, type Page } from "@playwright/test";

import { API } from "../playwright.config";
import { signIn } from "./people";

export const talk = (page: Page) => page.getByRole("region", { name: "Conversation with Genie" });
export const box = (page: Page) => page.getByRole("textbox", { name: "Message Genie" });
export const ticket = (page: Page) => page.getByRole("region", { name: "Order ticket" });
export const orderButton = (page: Page) => page.getByRole("button", { name: /^Place order for/ });

/** Marks that were checked, and marks that only repeat what the user asked for. */
export const stamps = (page: Page) => ticket(page).getByRole("list", { name: "Checked", exact: true });
export const unchecked = (page: Page) => ticket(page).getByRole("list", { name: "Not checked yet" });

export async function openChat(page: Page, profile: Record<string, unknown> = {}): Promise<string> {
  const token = await signIn(page, profile);
  await page.goto("/chat");
  await expect(box(page)).toBeVisible();
  return token;
}

/** Send a message once Genie has finished the last reply, since it takes one at a time. */
export async function say(page: Page, text: string): Promise<void> {
  await expect(page.getByRole("button", { name: "Send" })).toHaveAttribute("aria-disabled", "false");
  await box(page).fill(text);
  await box(page).press("Enter");
}

export async function countOrders(page: Page, token: string): Promise<number> {
  const response = await page.request.get(`${API}/api/orders`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  return (await response.json()).length;
}

export async function changeProfile(page: Page, token: string, changes: object): Promise<void> {
  const response = await page.request.patch(`${API}/api/me`, {
    headers: { Authorization: `Bearer ${token}` },
    data: changes,
  });
  expect(response.ok()).toBe(true);
}
