import { useCallback, useEffect, useReducer, useRef, useState } from "react";

import { asFailure, Failure, request, stream } from "./api";
import { askAgain, changeChat, NOT_ORDERED, openChat, type Ask, type Change, type Chat } from "./chat";
import { msUntil } from "./clock";
import { keepChatId, readChatId } from "./session";
import type { SavedChat } from "./types";

const LOOK_AGAIN_AFTER = 1_500;
// Longer than the server lets an abandoned reply hold a chat.
const MOST_LOOKS = 90;

/** What became of a request whose answer got lost. "Left" means the user went elsewhere. */
type Outcome = "answered" | "unanswered" | "unreachable" | "left";

/** A request, and how many messages the server had before it. */
type Sent = { ask: Ask; before: number };

/** The last thing that happened to the ticket during a reply. */
type Result = "order" | "preview" | null;

/** The current chat: opened from the server, then kept up to date by Genie's streams. */
export function useChat() {
  const [chat, change] = useReducer(reduce, null);
  const [failure, setFailure] = useState<Failure | null>(null);
  const [visit, setVisit] = useState({ fresh: false });
  const listening = useRef<AbortController | null>(null);
  const lastAsk = useRef<Ask | null>(null);
  // How many messages the server has, to tell one that never arrived from one that was cut off.
  const delivered = useRef(0);

  useEffect(() => {
    let left = false;
    async function open() {
      try {
        const id = visit.fresh ? await createChat() : await findOrCreateChat();
        if (left) return;
        await watchChat(id, (saved) => {
          if (left) return false;
          delivered.current = countMessages(saved);
          change({ type: "opened", saved });
          return true;
        });
      } catch (error) {
        if (!left) setFailure(asFailure(error));
      }
    }
    void open();
    return () => {
      left = true;
      listening.current?.abort();
      listening.current = null;
    };
  }, [visit]);

  const preview = chat?.preview;
  useEffect(() => {
    if (!preview) return;
    const check = () => {
      if (msUntil(preview.expires_at) <= 0) change({ type: "expired" });
    };
    const timer = setTimeout(check, Math.max(0, msUntil(preview.expires_at)) + 50);
    // Timers sleep when a phone does.
    document.addEventListener("visibilitychange", check);
    return () => {
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", check);
    };
  }, [preview]);

  /** Show the chat as the server has it. It is only a refresh, so a failure changes nothing. */
  const refresh = useCallback(async (controller: AbortController): Promise<void> => {
    try {
      const saved = await loadChat(readChatId()!);
      if (hasLeft(controller)) return;
      delivered.current = countMessages(saved);
      change({ type: "opened", saved });
    } catch {
      // What is on the screen stays.
    }
  }, []);

  /**
   * Find out what became of a request whose answer got lost, and show the chat as the server has
   * it. The request arrived if the server has more messages than it had before.
   */
  const recover = useCallback(async ({ ask, before }: Sent, controller: AbortController): Promise<Outcome> => {
    let outcome: Outcome = "left";
    try {
      await watchChat(readChatId()!, (saved) => {
        if (hasLeft(controller)) return false;
        if (saved.busy) return true;
        const arrived = countMessages(saved) > before;
        delivered.current = countMessages(saved);
        const trouble = ask.kind === "order" ? NOT_ORDERED : troubleFrom(asFailure(null));
        change({ type: "opened", saved, unsent: arrived ? undefined : { ask, trouble } });
        outcome = arrived && saved.messages.at(-1)?.text !== "" ? "answered" : "unanswered";
        return true;
      });
      return outcome;
    } catch (error) {
      if (hasLeft(controller)) return "left";
      change({ type: "trouble", trouble: troubleFrom(asFailure(error)) });
      return "unreachable";
    }
  }, []);

  /** Send a request and follow the reply. Returns the ticket event it led to, if any. */
  const deliver = useCallback(
    async (ask: Ask, controller: AbortController): Promise<Result> => {
      change({ type: "asked", ask });
      const before = delivered.current;
      const checks = new Set<string>();
      let ending: "done" | "error" | null = null;
      let result: Result = null;
      let voided = false;
      try {
        const { path, body } = describeRequest(readChatId()!, ask);
        for await (const event of stream(path, { method: "POST", body }, controller)) {
          if (hasLeft(controller)) return null;
          if (event.name === "order" || event.name === "preview") result = event.name;
          if (event.name === "tool_call" && event.data.tool === "preview_order") {
            checks.add(event.data.id);
          }
          if (event.name === "tool_result" && !event.data.ok) voided ||= checks.has(event.data.id);
          if (event.name === "error") {
            const { code, message, retryable } = event.data;
            change({ type: "trouble", trouble: { code, message, canRetry: retryable } });
          } else {
            change({ type: "event", event });
          }
          if (event.name === "done" || event.name === "error") {
            ending = event.name;
            delivered.current = before + 1;
            break;
          }
        }
      } catch (error) {
        if (hasLeft(controller)) return null;
        const refused = asFailure(error);
        if (!refused.unanswered) {
          change({ type: "trouble", trouble: troubleFrom(refused) });
          return null;
        }
      }
      if (hasLeft(controller)) return result;
      const isOrder = ask.kind === "order";
      if (ending === null || (ending === "error" && isOrder)) {
        // An order without a clear outcome is looked up, and never sent again.
        await recover({ ask, before }, controller);
      } else if (ending === "done" && !result && (isOrder || voided)) {
        // Genie answered and refused. The ticket on the screen is void, so show the cart as it is.
        await refresh(controller);
      }
      return result;
    },
    [recover, refresh],
  );

  /** Do one thing at a time, so that a double click can't send anything twice. */
  const once = useCallback(async (act: (controller: AbortController) => Promise<Result>) => {
    if (listening.current) return null;
    const controller = new AbortController();
    listening.current = controller;
    const result = await act(controller);
    if (listening.current === controller) listening.current = null;
    return result;
  }, []);

  const send = useCallback(
    (ask: Ask) => {
      lastAsk.current = ask;
      return once((controller) => deliver(ask, controller));
    },
    [once, deliver],
  );

  /** Try the last request again. First find out whether it was answered after all. */
  const retry = useCallback(() => {
    const last = chat?.exchanges.at(-1);
    const ask = last && (askAgain(last) ?? lastAsk.current);
    if (!ask) return;
    return once(async (controller) => {
      if (last.trouble?.code === "UNREACHABLE") {
        change({ type: "looking" });
        const sent = { ask, before: delivered.current };
        if ((await recover(sent, controller)) !== "unanswered") return null;
      }
      return ask.kind === "order" ? null : deliver(ask, controller);
    });
  }, [chat, once, deliver, recover]);

  /** Take a dish out of the cart, and say what went wrong if that didn't work. */
  const removeDish = useCallback(
    async (dishId: string): Promise<Failure | null> => {
      let problem: Failure | null = null;
      await once(async (controller) => {
        try {
          const path = `/api/cart/items/${dishId}`;
          await request(path, { method: "PUT", body: { quantity: 0 } });
        } catch (error) {
          problem = asFailure(error);
        }
        // The dish may be gone even if the answer got lost.
        await refresh(controller);
        return null;
      });
      return problem;
    },
    [once, refresh],
  );

  const reopen = useCallback((fresh: boolean) => {
    setFailure(null);
    change({ type: "closed" });
    setVisit({ fresh });
  }, []);

  return { chat, failure, send, retry, removeDish, reopen };
}

function reduce(chat: Chat | null, change: Change | { type: "closed" }): Chat | null {
  if (change.type === "closed") return null;
  if (change.type === "opened" && !change.unsent) return openChat(change.saved);
  if (change.type === "opened") return changeChat(openChat(change.saved), change);
  return chat && changeChat(chat, change);
}

/** Say whether the user left, and not that a silent server was given up on. */
function hasLeft({ signal }: AbortController): boolean {
  return signal.aborted && !(signal.reason instanceof Failure);
}

function troubleFrom({ code, message, unanswered, status }: Failure) {
  return { code, message, canRetry: unanswered || status >= 500 || code === "CHAT_BUSY" };
}

function describeRequest(id: string, ask: Ask): { path: string; body?: unknown } {
  const chat = `/api/genie/conversations/${id}`;
  switch (ask.kind) {
    case "message":
      return { path: `${chat}/messages`, body: { text: ask.text, retry: ask.retry ?? false } };
    case "ticket":
    case "usual":
      return { path: `${chat}/${ask.kind}` };
    case "order":
      return {
        path: `${chat}/order`,
        body: { confirmation_id: ask.confirmationId, ticked: ask.ticked },
      };
  }
}

const countMessages = (saved: SavedChat) =>
  saved.messages.filter((message) => message.role === "user").length;

const loadChat = (id: string) => request<SavedChat>(`/api/genie/conversations/${id}`);

/** Load the chat, and again until Genie has finished replying. Stop when show returns false. */
async function watchChat(id: string, show: (saved: SavedChat) => boolean): Promise<void> {
  for (let looks = 0; looks < MOST_LOOKS; looks++) {
    const saved = await loadChat(id);
    if (!show(saved) || !saved.busy) return;
    await new Promise((resolve) => setTimeout(resolve, LOOK_AGAIN_AFTER));
  }
}

async function createChat(): Promise<string> {
  const { id } = await request<{ id: string }>("/api/genie/conversations", { method: "POST" });
  keepChatId(id);
  return id;
}

async function findOrCreateChat(): Promise<string> {
  const id = readChatId();
  if (!id) return createChat();
  try {
    await loadChat(id);
    return id;
  } catch (error) {
    if (error instanceof Failure && error.status === 404) return createChat();
    throw error;
  }
}
