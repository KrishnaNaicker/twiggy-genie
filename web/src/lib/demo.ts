import { Failure, request } from "./api";
import { forgetDemoToken, readDemoToken, startSession } from "./session";
import type { Profile } from "./types";

// Sesame is here on purpose: no menu mentions it, so its ticket shows what "Not confirmed" means.
// The words under the button promise exactly this.
const DEMO_FOOD = { diet: "veg", allergens: ["peanut", "sesame"], city: "Delhi", budget: 500 };
const DEMO_ADDRESS = "Delhi centre (test address)";

/** Open this browser's demo account as new. Only make another one if it has stopped working. */
export async function openDemo(): Promise<void> {
  const token = (await resetDemoAccount()) ?? (await createDemoAccount());
  // This also leaves the old chat behind.
  startSession({ token, demo: true });
}

async function resetDemoAccount(): Promise<string | null> {
  const token = readDemoToken();
  if (!token) return null;
  try {
    const body = { ...DEMO_FOOD, address: DEMO_ADDRESS };
    await request<Profile>("/api/me", { method: "PATCH", body, token });
    return token;
  } catch (error) {
    // If the server is only slow or down, the account is still good.
    if (!(error instanceof Failure) || error.code !== "UNAUTHORIZED") throw error;
    forgetDemoToken();
    return null;
  }
}

/** The server gives a new demo account the same address as above. */
async function createDemoAccount(): Promise<string> {
  const { token } = await request<{ token: string }>("/api/eval/token", {
    method: "POST",
    body: DEMO_FOOD,
  });
  return token;
}
