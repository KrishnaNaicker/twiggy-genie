import { Failure, request } from "./api";
import { forgetDemoToken, readDemoToken, startSession } from "./session";
import type { Profile } from "./types";

// Sesame is here on purpose: no menu mentions it, so its ticket shows what "Not confirmed" means.
const DEMO_PROFILE = { diet: "veg", allergens: ["peanut", "sesame"], city: "Delhi", budget: 500 };

/** Sign in to this browser's demo account, and only make a new one if it has stopped working. */
export async function openDemo(): Promise<void> {
  const token = (await findDemoToken()) ?? (await createDemoToken());
  startSession({ token, demo: true });
}

async function findDemoToken(): Promise<string | null> {
  const token = readDemoToken();
  if (!token) return null;
  try {
    await request<Profile>("/api/me", { token });
    return token;
  } catch (error) {
    // If the server is only slow or down, the account is still good.
    if (!(error instanceof Failure) || error.code !== "UNAUTHORIZED") throw error;
    forgetDemoToken();
    return null;
  }
}

async function createDemoToken(): Promise<string> {
  const { token } = await request<{ token: string }>("/api/eval/token", {
    method: "POST",
    body: DEMO_PROFILE,
  });
  return token;
}
