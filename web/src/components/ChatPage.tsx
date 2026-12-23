"use client";

import { useChat } from "@/lib/useChat";
import styles from "./ChatPage.module.css";
import { Header } from "./Header";
import { Notice } from "./Notice";
import { Talk } from "./Talk";
import { Ticket } from "./Ticket";
import { TicketHead } from "./TicketHead";
import { Waiting } from "./Waiting";
import { Write } from "./Write";

export function ChatPage() {
  const { chat, failure, send, retry, reopen } = useChat();

  return (
    <div className={styles.app}>
      <div className={styles.chat}>
        <Header />
        <main className={styles.main}>
          <h1 className="sr">Chat with Genie</h1>
          {chat ? (
            <>
              <Talk
                chat={chat}
                onSend={(text) => send({ kind: "message", text })}
                onRetry={retry}
                onNewChat={() => reopen(true)}
              />
              <Write
                working={chat.working}
                hint={
                  chat.asking
                    ? "Your answer"
                    : chat.exchanges.length
                      ? "Change a dish or ask a question"
                      : "What are you hungry for?"
                }
                onSend={(text) => send({ kind: "message", text })}
                onNewChat={chat.exchanges.length ? () => reopen(true) : undefined}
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
      <aside className={styles.leaf} aria-label="Your ticket">
        <TicketHead chat={chat} />
        {chat && (
          <Ticket
            chat={chat}
            onOrder={(confirmationId, ticked) => send({ kind: "order", confirmationId, ticked })}
            onRenew={() => send({ kind: "ticket" })}
          />
        )}
      </aside>
    </div>
  );
}
