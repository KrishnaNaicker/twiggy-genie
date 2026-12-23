import type { Chat } from "@/lib/chat";
import styles from "./TicketHead.module.css";
import { Tiffin } from "./Tiffin";

/** The tiffin standing on the ticket, and where the order stands in a few words. */
export function TicketHead({ chat }: { chat: Chat | null }) {
  const { title, line } = describe(chat);
  return (
    <div className={styles.top}>
      <Tiffin className={styles.tiffin} steam={chat?.working ? "rising" : "none"} />
      <div className={styles.head} aria-live="polite">
        <h2>{title}</h2>
        <p>{line}</p>
      </div>
    </div>
  );
}

function describe(chat: Chat | null): { title: string; line: string } {
  if (!chat) return { title: "Your ticket", line: "Nothing on it yet." };
  const { cart, preview, expired, placed, working } = chat;
  const count = cart.lines.reduce((sum, line) => sum + line.quantity, 0);
  if (count === 0 && placed) {
    return { title: "Order placed", line: `About ${placed.order.eta_minutes} min to your door.` };
  }
  if (preview && !expired) return { title: "Your ticket is ready", line: "Nothing is ordered yet." };
  if (working) {
    const soFar = `${count} ${count === 1 ? "dish" : "dishes"} so far, ₹${cart.total}`;
    return { title: "Writing your ticket", line: count ? soFar : "No dishes on it yet." };
  }
  if (count === 0) return { title: "Your ticket", line: "Nothing on it yet." };
  return {
    title: expired ? "This ticket ran out of time" : "Your order so far",
    line: "Nothing is ordered yet.",
  };
}
