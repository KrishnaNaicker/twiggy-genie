import { expect, test } from "@playwright/test";

test("the page runs under its own content security policy", async ({ page }) => {
  const problems: string[] = [];
  page.on("console", (message) => message.type() === "error" && problems.push(message.text()));
  page.on("pageerror", (error) => problems.push(error.message));

  await page.goto("/");
  await page.waitForLoadState("networkidle");

  expect(problems).toEqual([]);
});

test("injected HTML and outside addresses are blocked", async ({ page }) => {
  await page.goto("/");

  const outcome = await page.evaluate(async () => {
    document.body.insertAdjacentHTML("beforeend", `<img src="x" onerror="window.injected = true">`);
    const sent = await fetch("https://example.com/").then(
      () => "sent",
      () => "blocked",
    );
    return { sent, injected: "injected" in window };
  });

  expect(outcome).toEqual({ sent: "blocked", injected: false });
});
