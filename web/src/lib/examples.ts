import type { Profile } from "./types";

/**
 * What to try in a new chat: one for the message box, and two to press. Each has to have a real
 * answer in the user's city and diet, which e2e/examples.spec.ts checks against the menus.
 */
export function pickExamples({ city, diet }: Pick<Profile, "city" | "diet">) {
  return {
    // Jain food here is hardly ever spicy.
    hint: diet === "jain" ? "Something mild under ₹300" : "Something spicy under ₹300",
    buttons: [
      "A light lunch in 30 minutes",
      // Delhi has no South Indian kitchen, but it does have desserts.
      city === "Delhi" ? "Something sweet under ₹200" : "A plate of idli sambar",
    ],
  };
}
