"use client";

import { useEffect, useRef, useState, type KeyboardEvent } from "react";

import type { Ask, Chat } from "@/lib/chat";
import { indianHour, mealAt, pickExamples } from "@/lib/examples";
import type { Profile, TicketLine } from "@/lib/types";
import { useChat } from "@/lib/useChat";
import { useIsPhone } from "@/lib/useIsPhone";
import { useLoad } from "@/lib/useLoad";
import { useOrder } from "@/lib/useOrder";
import { useReadAloud } from "@/lib/useReadAloud";
import { wordsFor, WordsContext, type Words } from "@/lib/words";
import styles from "./ChatPage.module.css";
import { Header } from "./Header";
import { Notice } from "./Notice";
import { Talk } from "./Talk";
import { Ticket } from "./Ticket";
import { TicketHead } from "./TicketHead";
import { Waiting } from "./Waiting";
import { Write } from "./Write";

export function ChatPage() {
  const { chat, failure, send, retry, removeDish, reopen } = useChat();
  const { data: profile, refresh: reloadProfile } = useLoad<Profile>("/api/me");
  // It stays the same while a chat is open, so that no button changes under a finger.
  const [meal, setMeal] = useState(() => mealAt(indianHour()));
  const examples = profile && pickExamples(profile, meal);
  const tracking = useOrder(chat?.placed?.order.order_id);
  // On a phone the ticket is a sheet. It stays shut until it is tapped, so it never covers a reply.
  const phone = useIsPhone();
  const [open, setOpen] = useState(false);
  const toggle = useRef<HTMLButtonElement>(null);
  const covered = phone && open;
  const words = wordsFor(chat?.language);
  // Tells screen readers and spell checkers what they are reading.
  const lang = chat?.language === "hinglish" ? "hi-Latn" : undefined;

  // Only the reply to a spoken message is read out, and all of it: the server ends a ticket's reply
  // with the total, whatever isn't confirmed, and the question.
  const { reading, read, stop: stopReading, prepare } = useReadAloud();
  const spokenTo = useRef(false);
  const answer = chat && !chat.working ? describeAnswer(chat, words) : undefined;
  useEffect(() => {
    if (!answer || !spokenTo.current) return;
    spokenTo.current = false;
    read(answer);
  }, [answer, read]);

  /** Send a message. Whatever is still being read out belongs to an older one. */
  function write(text: string, spoken = false) {
    stopReading();
    spokenTo.current = spoken;
    if (spoken) prepare();
    void send({ kind: "message", text });
  }

  function shut() {
    setOpen(false);
    toggle.current?.focus();
  }

  function startNewChat() {
    // It may have been changed in another tab.
    reloadProfile();
    setMeal(mealAt(indianHour()));
    stopReading();
    reopen(true);
  }

  /** The answer is in the chat, so the sheet gets out of its way. */
  function swap(dish: TicketLine) {
    if (covered) shut();
    write(words.swap(dish.name));
  }

  /** Press a button that has a reply of its own. If it leads elsewhere, the reason is in the chat. */
  async function press(ask: Ask, wanted: "order" | "preview") {
    stopReading();
    if ((await send(ask)) !== wanted && covered) shut();
  }

  function closeOnEscape(event: KeyboardEvent) {
    if (event.key === "Escape" && covered) shut();
  }

  return (
    <WordsContext value={words}>
      <div className={styles.app}>
        <div className={styles.chat}>
          <Header />
          <main className={styles.main} lang={lang} inert={covered}>
            <h1 className="sr">Chat with Genie</h1>
            {chat ? (
              <>
                <Talk
                  chat={chat}
                  profile={profile}
                  examples={examples}
                  orderStatus={tracking.status}
                  onSend={write}
                  onUsual={() => press({ kind: "usual" }, "preview")}
                  onRetry={retry}
                  onNewChat={startNewChat}
                />
                <Write
                  working={chat.working}
                  hint={
                    chat.asking
                      ? words.yourAnswer
                      : chat.exchanges.length
                        ? words.changeOrAsk
                        : (examples?.hint ?? "Tell Genie what you’d like")
                  }
                  onSend={write}
                  reading={reading}
                  onStopReading={stopReading}
                  onNewChat={chat.exchanges.length ? startNewChat : undefined}
                />
              </>
            ) : (
              <div className={styles.opening}>
                {failure ? (
                  <Notice onAction={() => reopen(false)}>{failure.message}</Notice>
                ) : (
                  <Waiting>Opening your chat</Waiting>
                )}
              </div>
            )}
          </main>
        </div>
        <aside
          className={`${styles.leaf} ${open ? "" : styles.shut}`}
          aria-label="Your ticket"
          lang={lang}
          onKeyDown={closeOnEscape}
        >
          <TicketHead chat={chat} status={tracking.status} shut={phone && !open}>
            <button
              ref={toggle}
              type="button"
              className={styles.toggle}
              aria-expanded={open}
              aria-controls="ticket"
              aria-label={open ? "Hide ticket" : "Show ticket"}
              onClick={() => setOpen(!open)}
            >
              <svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M5 8l6 6 6-6" />
              </svg>
            </button>
          </TicketHead>
          <div id="ticket" className={styles.sheet}>
            {chat && (
              <Ticket
                chat={chat}
                tracking={tracking}
                onOrder={(confirmationId, ticked) =>
                  press({ kind: "order", confirmationId, ticked }, "order")
                }
                onRenew={() => press({ kind: "ticket" }, "preview")}
                onSwap={swap}
                onRemove={(dish) => removeDish(dish.dish_id)}
              />
            )}
          </div>
        </aside>
      </div>
    </WordsContext>
  );
}

/** The last thing Genie said, or what went wrong instead. */
function describeAnswer({ exchanges }: Chat, words: Words): string | undefined {
  const last = exchanges.at(-1);
  if (!last?.trouble) return last?.reply;
  return words.problems[last.trouble.code] ?? last.trouble.message;
}
