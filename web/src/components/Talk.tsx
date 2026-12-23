"use client";

import { useEffect, useRef } from "react";

import { findPlacing, type Chat, type Exchange } from "@/lib/chat";
import type { OrderStatus } from "@/lib/types";
import buttons from "./Button.module.css";
import { Notice } from "./Notice";
import { Progress } from "./Progress";
import { Steps } from "./Steps";
import styles from "./Talk.module.css";

const EXAMPLES = ["A light lunch in 30 minutes", "Paneer biryani, but no nuts"];

type Props = {
  chat: Chat;
  /** How this chat's latest order is doing. */
  orderStatus: OrderStatus | null;
  onSend: (text: string) => void;
  onRetry: () => void;
  onNewChat: () => void;
};

export function Talk({ chat, orderStatus, onSend, onRetry, onNewChat }: Props) {
  const { exchanges, working } = chat;
  const last = exchanges.at(-1);
  const placing = findPlacing(chat);
  const talk = useRef<HTMLDivElement>(null);
  const following = useRef(true);

  // Keep the newest words in view, unless the user has scrolled up to read.
  useEffect(() => {
    following.current = true;
  }, [last?.id]);
  useEffect(() => {
    const box = talk.current;
    if (box && following.current) box.scrollTop = box.scrollHeight;
  }, [exchanges, orderStatus]);

  // A phone's keyboard makes the chat shorter, which would hide its end.
  useEffect(() => {
    const box = talk.current;
    if (!box) return;
    const resized = new ResizeObserver(() => {
      if (following.current) box.scrollTop = box.scrollHeight;
    });
    resized.observe(box);
    return () => resized.disconnect();
  }, []);

  function noteScroll() {
    const box = talk.current;
    if (box) following.current = box.scrollHeight - box.scrollTop - box.clientHeight < 60;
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
            <p className={styles.ask}>What are you hungry for?</p>
            <ul>
              {EXAMPLES.map((example) => (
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
        {working ? "Genie is working" : (last?.reply ?? "")}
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
  return (
    <div className={styles.exchange}>
      <p className={byButton ? styles.pressed : styles.ask}>
        <span className="sr">You: </span>
        {asked}
      </p>
      {(steps.length > 0 || working) && (
        <Steps steps={steps} working={working} startsOpen={isLast} />
      )}
      {splitParagraphs(reply).map((paragraph, index) => (
        <p key={index} className={styles.say}>
          {paragraph}
        </p>
      ))}
      {orderStatus && <Progress status={orderStatus} />}
      {trouble &&
        (!isLast ? (
          <p className={styles.pressed}>{trouble.message}</p>
        ) : trouble.code === "CHAT_FULL" ? (
          <Notice action="Start a new chat" onAction={onNewChat}>
            {trouble.message}
          </Notice>
        ) : (
          <Notice onAction={trouble.canRetry ? onRetry : undefined}>{trouble.message}</Notice>
        ))}
    </div>
  );
}

const splitParagraphs = (text: string) => text.split(/\n+/).filter((line) => line.trim());
