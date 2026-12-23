import { noteServerTime } from "./clock";
import { expireSession, readSession } from "./session";
import { readEvents } from "./stream";
import type { StreamEvent } from "./types";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// A sleeping server takes up to a minute to wake.
const LONGEST_WAIT = 75_000;

/** A request that didn't work, with a message that is ready to show. */
export class Failure extends Error {
  constructor(
    readonly code: string,
    message: string,
    readonly status = 0,
    readonly fields: Record<string, string> = {},
  ) {
    super(message);
  }

  /** The server never answered, so nobody knows whether it did anything. */
  get unanswered(): boolean {
    return this.code === "UNREACHABLE";
  }
}

export function unreachable(): Failure {
  return new Failure(
    "UNREACHABLE",
    "I can’t reach the kitchen right now. Check your connection, or try again in a moment.",
  );
}

export function asFailure(error: unknown): Failure {
  return error instanceof Failure ? error : unreachable();
}

type Options = { method?: "GET" | "POST" | "PATCH"; body?: unknown; token?: string };

export async function request<T>(path: string, options: Options = {}): Promise<T> {
  const response = await send(path, options, AbortSignal.timeout(LONGEST_WAIT));
  if (response.status === 204) return undefined as T;
  try {
    return (await response.json()) as T;
  } catch {
    throw unreachable();
  }
}

/** Start a sleeping server early, while the user is still reading. */
export function wakeServer(): void {
  fetch(`${API}/health`).catch(() => {});
}

/**
 * Post to one of Genie's routes and hand over each event as it arrives.
 *
 * The controller is the caller's, to stop listening. Aborting it also stops Genie.
 */
export async function* stream(
  path: string,
  body: unknown,
  controller: AbortController,
): AsyncGenerator<StreamEvent> {
  const giveUp = setTimeout(() => controller.abort(unreachable()), LONGEST_WAIT);
  let response: Response;
  try {
    response = await send(path, { method: "POST", body }, controller.signal);
  } finally {
    clearTimeout(giveUp);
  }
  if (!response.body) throw unreachable();
  yield* readEvents(response.body);
}

async function send(path: string, options: Options, signal: AbortSignal): Promise<Response> {
  const token = options.token ?? readSession()?.token;
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (options.body !== undefined) headers["Content-Type"] = "application/json";
  let response: Response;
  try {
    response = await fetch(API + path, {
      method: options.method ?? "GET",
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
      cache: "no-store",
      signal,
    });
  } catch {
    throw unreachable();
  }
  noteServerTime(response.headers.get("Date"));
  if (response.ok) return response;
  const failure = await readFailure(response);
  // Only the current login may end the session. A stale demo token is checked on its own.
  if (failure.code === "UNAUTHORIZED" && token === readSession()?.token) expireSession();
  throw failure;
}

async function readFailure(response: Response): Promise<Failure> {
  try {
    const { code, message, details } = await response.json();
    if (typeof code === "string" && typeof message === "string") {
      return new Failure(code, message, response.status, details);
    }
  } catch {
    // Something between us and the server answered instead.
  }
  return unreachable();
}
