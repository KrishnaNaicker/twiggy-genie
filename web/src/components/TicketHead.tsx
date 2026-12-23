import type { ReactNode } from "react";

import type { Chat } from "@/lib/chat";
import { rupees } from "@/lib/money";
import styles from "./TicketHead.module.css";
import { Tiffin } from "./Tiffin";

type Props = {
  chat: Chat | null;
  /** Only this bar shows, so it has to carry the total too. */
  shut: boolean;
  children: ReactNode;
};

/** The tiffin standing on the ticket, and where the order stands in a few words. */
export function TicketHead({ chat, shut, children }: Props) {
  const { title, line } = describe(chat, shut);
  return (
    <div className={styles.top}>
      <Tiffin className={styles.tiffin} steam={chat?.working ? "rising" : "none"} />
      <div className={styles.head} aria-live="polite">
        <h2>{title}</h2>
        <p>{line}</p>
      </div>
      {children}
    </div>
  );
}

function describe(chat: Chat | null, shut: boolean): { title: string; line: string } {
  if (!chat) return { title: "Your ticket", line: "Nothing on it yet." };
  const { cart, preview, expired, placed, working } = chat;
  const count = cart.lines.reduce((sum, line) => sum + line.quantity, 0);
  if (count === 0 && placed) {
    return { title: "Order placed", line: `About ${placed.order.eta_minutes} min to your door.` };
  }
  if (preview && !expired) {
    const total = `${rupees(preview.total)}, about ${cart.eta_minutes} min`;
    return { title: "Your ticket is ready", line: shut ? total : "Nothing is ordered yet." };
  }
  if (working) {
    const soFar = `${count} ${count === 1 ? "dish" : "dishes"} so far, ${rupees(cart.total)}`;
    return { title: "Writing your ticket", line: count ? soFar : "No dishes on it yet." };
  }
  if (count === 0) return { title: "Your ticket", line: "Nothing on it yet." };
  return {
    title: expired ? "This ticket ran out of time" : "Your order so far",
    line: "Nothing is ordered yet.",
  };
}
