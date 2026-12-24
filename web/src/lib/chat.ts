// What the chat page shows, and how each event changes it.

import type {
  Cart,
  DoneReason,
  Language,
  Limits,
  PlacedTicket,
  Preview,
  SavedChat,
  SavedMessage,
  StreamEvent,
  Usual,
} from "./types";
import { wordsFor } from "./words";

export type Step = {
  id: string;
  tool: string;
  text: string;
  state: "running" | "ok" | "failed";
};

/** What the user can ask Genie for: a message, or one of the buttons. */
export type Ask =
  | { kind: "message"; text: string; retry?: boolean }
  | { kind: "ticket" }
  | { kind: "usual" }
  | { kind: "order"; confirmationId: string; ticked: string[] };

export type Trouble = { code: string; message: string; canRetry: boolean };

/** One thing the user asked, and everything Genie did and said about it. */
export type Exchange = {
  id: number;
  asked: string;
  byButton: boolean;
  steps: Step[];
  reply: string;
  trouble?: Trouble;
};

export type Chat = {
  exchanges: Exchange[];
  working: boolean;
  /** Genie needs one answer before going on. */
  asking: boolean;
  cart: Cart;
  limits: Limits;
  preview: Preview | null;
  /** The ticket on screen ran out of time. */
  expired: boolean;
  placed: PlacedTicket | null;
  /** The stamps have only just come in, so they may land. After a reload they are simply there. */
  justChecked: boolean;
  /** The order went through a moment ago, so the lid lifts. Never after a reload. */
  justPlaced: boolean;
  /** The server decides it, from what the user writes. */
  language: Language;
  /** Something to offer before the chat has started. */
  usual: Usual | null;
};

export type Change =
  | { type: "opened"; saved: SavedChat; unsent?: { ask: Ask; trouble: Trouble } }
  | { type: "asked"; ask: Ask }
  | { type: "event"; event: StreamEvent }
  | { type: "trouble"; trouble: Trouble }
  | { type: "looking" }
  | { type: "expired" };

const NO_CART: Cart = {
  restaurant_id: null,
  restaurant_name: null,
  restaurant_rating: null,
  lines: [],
  total: 0,
  eta_minutes: null,
  deliverable: true,
  delivery_problem: null,
};

// The server saves the same words when a button is pressed.
export const BUTTON_WORDS = {
  ticket: "Asked for a fresh ticket.",
  order: "Pressed Place order on the ticket.",
  usual: "Asked for the usual.",
};

export const NOT_ORDERED: Trouble = {
  code: "NOT_ORDERED",
  message: "That didn’t go through. I checked, and nothing was ordered.",
  canRetry: false,
};

/** Explain a reply that never came. For an order, the server knows whether it was placed. */
function finishCutOff(exchange: Exchange, saved: SavedChat): void {
  if (exchange.asked !== BUTTON_WORDS.order) {
    const message = "Genie was cut off before finishing this.";
    exchange.trouble = { code: "CUT_OFF", message, canRetry: true };
  } else if (saved.placed && saved.cart.lines.length === 0) {
    exchange.reply = wordsFor(saved.language).wasPlaced(saved.placed.order.order_id);
  } else {
    exchange.trouble = NOT_ORDERED;
  }
}

/**
 * Work out what the user asked, to ask it again. An order is never asked twice, and the server
 * doesn't repeat what a cut-off message already did.
 */
export function askAgain(exchange: Exchange): Ask | null {
  if (!exchange.byButton) return { kind: "message", text: exchange.asked, retry: true };
  if (exchange.asked === BUTTON_WORDS.usual) return { kind: "usual" };
  return exchange.asked === BUTTON_WORDS.ticket ? { kind: "ticket" } : null;
}

export function openChat(saved: SavedChat): Chat {
  const exchanges = readExchanges(saved.messages);
  const last = exchanges.at(-1);
  if (last && !last.reply && !saved.busy) finishCutOff(last, saved);
  return {
    exchanges,
    working: saved.busy,
    asking: false,
    cart: saved.cart,
    limits: saved.limits,
    preview: saved.preview,
    expired: false,
    placed: saved.placed,
    justChecked: false,
    justPlaced: false,
    language: saved.language,
    usual: saved.usual,
  };
}

/** Say whether the profile has changed so that something in the cart may no longer be ordered. */
export const hasMisfit = (cart: Cart) => cart.lines.some((line) => !line.safe_for_you);

/** Find where the latest order was placed, which is where its progress belongs. */
export function findPlacing({ exchanges, placed }: Chat): Exchange | undefined {
  if (!placed) return undefined;
  const isPlacing = (step: Step) => step.tool === "place_order" && step.state === "ok";
  return (
    exchanges.findLast((exchange) => exchange.steps.some(isPlacing)) ??
    // Its answer got lost, so there is only the button press to go by.
    exchanges.findLast((exchange) => exchange.asked === BUTTON_WORDS.order)
  );
}

function readExchanges(messages: SavedMessage[]): Exchange[] {
  const exchanges: Exchange[] = [];
  for (const message of messages) {
    if (message.role === "user") {
      // Trying again sends the same words, so only the last try is worth showing.
      const previous = exchanges.at(-1);
      if (previous && !previous.reply && previous.asked === message.text) exchanges.pop();
      exchanges.push({
        id: exchanges.length,
        asked: message.text,
        byButton: message.by_button,
        steps: [],
        reply: "",
      });
      continue;
    }
    const exchange = exchanges.at(-1);
    if (!exchange) continue;
    exchange.reply = message.text;
    exchange.steps = message.steps.map((step) => ({
      id: step.id,
      tool: step.tool,
      text: step.summary,
      state: step.ok ? "ok" : "failed",
    }));
  }
  return exchanges;
}

export function changeChat(chat: Chat, change: Change): Chat {
  switch (change.type) {
    case "opened":
      return change.unsent
        ? changeChat(ask(openChat(change.saved), change.unsent.ask), {
            type: "trouble",
            trouble: change.unsent.trouble,
          })
        : openChat(change.saved);
    case "asked":
      return ask(chat, change.ask);
    case "event":
      return hear(chat, change.event);
    case "trouble":
      // A half-written reply isn't saved, so it can't stay on the screen either.
      return {
        ...updateLast(chat, (last) => ({
          ...last,
          reply: "",
          steps: last.steps.filter((step) => step.state !== "running"),
          trouble: change.trouble,
        })),
        working: false,
      };
    case "looking":
      return { ...updateLast(chat, (last) => ({ ...last, trouble: undefined })), working: true };
    case "expired":
      return { ...chat, expired: true };
  }
}

function ask(chat: Chat, asked: Ask): Chat {
  const text = asked.kind === "message" ? asked.text : BUTTON_WORDS[asked.kind];
  const last = chat.exchanges.at(-1);
  const earlier = last?.trouble && last.asked === text ? chat.exchanges.slice(0, -1) : chat.exchanges;
  const exchange: Exchange = {
    id: (last?.id ?? -1) + 1,
    asked: text,
    byButton: asked.kind !== "message",
    steps: [],
    reply: "",
  };
  return { ...chat, exchanges: [...earlier, exchange], working: true, asking: false };
}

function hear(chat: Chat, { name, data }: StreamEvent): Chat {
  switch (name) {
    case "language":
      return { ...chat, language: data.language };
    case "text":
      return updateLast(chat, (last) => ({ ...last, reply: last.reply + data.text }));
    case "tool_call": {
      const step: Step = { id: data.id, tool: data.tool, text: data.label, state: "running" };
      return updateLast(chat, (last) => ({ ...last, steps: [...last.steps, step] }));
    }
    case "tool_result":
      return updateLast(chat, (last) => ({
        ...last,
        steps: last.steps.map((step) =>
          step.id === data.id
            ? { ...step, text: data.summary, state: data.ok ? "ok" : "failed" }
            : step,
        ),
      }));
    case "cart":
      return {
        ...chat,
        cart: keepRating(chat.cart, data.cart),
        justPlaced: false,
        limits: data.limits,
        preview: null,
        expired: false,
      };
    case "preview":
      return {
        ...chat,
        preview: data,
        justChecked: true,
        cart: keepRating(chat.cart, data.cart),
        expired: false,
      };
    case "order":
      return {
        ...chat,
        placed: chat.preview && { order: data, ticket: { ...chat.preview, cart: chat.cart } },
        justPlaced: true,
        preview: null,
        cart: NO_CART,
      };
    case "done":
      return { ...chat, working: false, asking: asksForAnAnswer(data.reason) };
    default:
      // New kinds of events may be added, and an error is dealt with before it gets here.
      return chat;
  }
}

const asksForAnAnswer = (reason: DoneReason) => reason === "question";

function keepRating(shown: Cart, latest: Cart): Cart {
  // Genie only knows the rating right after a search.
  const same = shown.restaurant_id === latest.restaurant_id;
  return latest.restaurant_rating === null && same
    ? { ...latest, restaurant_rating: shown.restaurant_rating }
    : latest;
}

function updateLast(chat: Chat, update: (last: Exchange) => Exchange): Chat {
  const last = chat.exchanges.at(-1);
  if (!last) return chat;
  return { ...chat, exchanges: [...chat.exchanges.slice(0, -1), update(last)] };
}
