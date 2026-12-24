"use client";

import { useCallback, useEffect, useLayoutEffect, useRef } from "react";

import { BUTTON_WORDS, findPlacing, type Chat, type Exchange } from "@/lib/chat";
import type { Examples } from "@/lib/examples";
import { plainText, readMarkdown } from "@/lib/markdown";
import { joinWords } from "@/lib/marks";
import { rupees } from "@/lib/money";
import type { OrderStatus, Profile } from "@/lib/types";
import { useWords } from "@/lib/words";
import buttons from "./Button.module.css";
import { Notice } from "./Notice";
import { ProfileLine } from "./ProfileLine";
import { Progress } from "./Progress";
import { Reply } from "./Reply";
import { Steps } from "./Steps";
import styles from "./Talk.module.css";

type Props = {
  chat: Chat;
  profile: Profile | undefined;
  /** What to try first. It waits for the profile. */
  examples: Examples | undefined;
  /** How this chat's latest order is doing. */
  orderStatus: OrderStatus | null;
  onSend: (text: string) => void;
  onUsual: () => void;
  onRetry: () => void;
  onNewChat: () => void;
};

export function Talk({ chat, profile, examples, orderStatus, onSend, onUsual, onRetry, onNewChat }: Props) {
  const words = useWords();
  const { exchanges, working } = chat;
  const last = exchanges.at(-1);
  const placing = findPlacing(chat);
  const talk = useRef<HTMLDivElement>(null);
  const following = useRef(true);
  const lastTop = useRef(0);

  // Keep the newest words in view, unless the user has scrolled up to read. This happens before
  // the browser reports any scrolling, so new words are never taken for the user's doing.
  useLayoutEffect(() => {
    following.current = true;
  }, [last?.id]);
  const follow = useCallback(() => {
    const box = talk.current;
    if (!box || !following.current) return;
    box.scrollTop = box.scrollHeight;
    lastTop.current = box.scrollTop;
  }, []);
  useLayoutEffect(follow, [follow, exchanges, orderStatus]);

  // A phone's keyboard makes the chat shorter, which would hide its end.
  useEffect(() => {
    const box = talk.current;
    if (!box) return;
    const resized = new ResizeObserver(follow);
    resized.observe(box);
    return () => resized.disconnect();
  }, [follow]);

  function noteScroll() {
    const box = talk.current;
    if (!box) return;
    // Being far from the end isn't enough: more may have come in since the last scroll down.
    const atEnd = box.scrollHeight - box.scrollTop - box.clientHeight < 60;
    if (atEnd) following.current = true;
    else if (box.scrollTop < lastTop.current) following.current = false;
    lastTop.current = box.scrollTop;
  }

  return (
    <div
      ref={talk}
      className={styles.talk}
      onScroll={noteScroll}
      role="region"
      aria-label="Conversation with Genie"
      tabIndex={0}
    >
      <div className={styles.inner}>
        {exchanges.length === 0 && (
          <div className={styles.start}>
            <ProfileLine profile={profile} />
            <p className={styles.ask}>What are you hungry for?</p>
            <ul>
              {chat.usual && (
                <li className={styles.usual}>
                  <button type="button" className={buttons.plain} onClick={onUsual}>
                    {words.usualFrom(chat.usual.restaurant_name)}
                  </button>
                  <p>
                    {joinWords(
                      chat.usual.lines.map((line) => `${line.quantity} ${line.name}`),
                      words.and,
                    )}
                    , {rupees(chat.usual.total)}
                  </p>
                </li>
              )}
              {(examples?.buttons ?? []).map((example) => (
                <li key={example}>
                  <button type="button" className={buttons.plain} onClick={() => onSend(example)}>
                    {example}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
        {exchanges.map((exchange) => (
          <ExchangeView
            key={exchange.id}
            exchange={exchange}
            isLast={exchange === last}
            working={working && exchange === last}
            orderStatus={exchange === placing ? orderStatus : null}
            onRetry={onRetry}
            onNewChat={onNewChat}
          />
        ))}
      </div>
      {/* Read out each reply once it is whole, not word by word. */}
      <p className="sr" role="status">
        {working ? "Genie is working" : plainText(readMarkdown(last?.reply ?? ""))}
      </p>
    </div>
  );
}

type ExchangeProps = {
  exchange: Exchange;
  isLast: boolean;
  working: boolean;
  orderStatus: OrderStatus | null;
  onRetry: () => void;
  onNewChat: () => void;
};

function ExchangeView(props: ExchangeProps) {
  const { exchange, isLast, working, orderStatus, onRetry, onNewChat } = props;
  const { asked, byButton, steps, reply, trouble } = exchange;
  const words = useWords();
  // The server keeps a pressed button in English, so that it is always the same words.
  const pressed = {
    [BUTTON_WORDS.order]: words.pressedOrder,
    [BUTTON_WORDS.ticket]: words.askedForTicket,
    [BUTTON_WORDS.usual]: words.askedForUsual,
  }[asked];
  const problem = trouble && (words.problems[trouble.code] ?? trouble.message);
  return (
    <div className={styles.exchange}>
      <p className={byButton ? styles.pressed : styles.ask}>
        <span className="sr">You: </span>
        {(byButton && pressed) || asked}
      </p>
      {(steps.length > 0 || working) && (
        <Steps steps={steps} working={working} startsOpen={isLast} />
      )}
      {reply && <Reply text={reply} unfinished={working} />}
      {orderStatus && <Progress status={orderStatus} />}
      {trouble &&
        (!isLast ? (
          <p className={styles.pressed}>{problem}</p>
        ) : trouble.code === "CHAT_FULL" ? (
          <Notice action={words.startNewChat} onAction={onNewChat}>
            {problem}
          </Notice>
        ) : (
          <Notice onAction={trouble.canRetry ? onRetry : undefined}>{problem}</Notice>
        ))}
    </div>
  );
}
