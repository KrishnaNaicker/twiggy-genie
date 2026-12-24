// Who is signed in on this browser.
//
// The token lives in localStorage and travels in a header. A cookie from the API would be a
// third-party cookie here, which Safari and private windows block.

import { useSyncExternalStore } from "react";

export type Session = { token: string; demo: boolean };

const TOKEN = "genie.token";
const DEMO_TOKEN = "genie.demo";
const CHAT = "genie.chat";
const MIC = "genie.mic";

// Used when the browser refuses to store anything, so the site still works in this tab.
const memory = new Map<string, string>();
const listeners = new Set<() => void>();

function read(key: string): string | null {
  try {
    return localStorage.getItem(key) ?? memory.get(key) ?? null;
  } catch {
    return memory.get(key) ?? null;
  }
}

function write(key: string, value: string | null): void {
  if (value === null) memory.delete(key);
  else memory.set(key, value);
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch {
    // The copy in memory has to do.
  }
}

export function readSession(): Session | null {
  const token = read(TOKEN);
  return token ? { token, demo: token === read(DEMO_TOKEN) } : null;
}

export function startSession({ token, demo }: Session): void {
  expired = false;
  if (demo) write(DEMO_TOKEN, token);
  write(CHAT, null);
  write(TOKEN, token);
  announce();
}

/** Leave this account. The demo account is kept, so that the next click on the button reuses it. */
export function endSession(): void {
  write(CHAT, null);
  write(TOKEN, null);
  announce();
}

/** The server no longer accepts the token, so the user has to log in again. */
export function expireSession(): void {
  expired = readSession()?.demo === false;
  endSession();
}

let expired = false;
export const loginExpired = () => expired;

export const readDemoToken = () => read(DEMO_TOKEN);
export const forgetDemoToken = () => write(DEMO_TOKEN, null);
export const readChatId = () => read(CHAT);
export const keepChatId = (id: string | null) => write(CHAT, id);

/** A browser listens for one language at a time. */
export type MicLanguage = "en-IN" | "hi-IN";
export const readMicLanguage = (): MicLanguage => (read(MIC) === "hi-IN" ? "hi-IN" : "en-IN");
export const keepMicLanguage = (language: MicLanguage) => write(MIC, language);

function announce(): void {
  listeners.forEach((listener) => listener());
}

function subscribe(listener: () => void): () => void {
  // Logging out in one tab logs out the others too.
  const onStorage = (event: StorageEvent) => {
    if (event.key !== null && event.key !== TOKEN) return;
    memory.clear();
    listener();
  };
  listeners.add(listener);
  window.addEventListener("storage", onStorage);
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", onStorage);
  };
}

type State = "unknown" | "out" | "in" | "demo";

function snapshot(): State {
  const session = readSession();
  if (!session) return "out";
  return session.demo ? "demo" : "in";
}

/** Say whether someone is signed in. It is unknown until the page's script runs. */
export function useSessionState(): State {
  return useSyncExternalStore(subscribe, snapshot, () => "unknown");
}
