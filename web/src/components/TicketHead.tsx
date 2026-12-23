"use client";

import { useEffect, useRef, type ReactNode } from "react";

import { hasMisfit, type Chat } from "@/lib/chat";
import { rupees } from "@/lib/money";
import { describeWait, STAGES } from "@/lib/progress";
import type { OrderStatus } from "@/lib/types";
import { useKeyboardUser } from "@/lib/useKeyboardUser";
import styles from "./TicketHead.module.css";
import { Tiffin } from "./Tiffin";

type Props = {
  chat: Chat | null;
  /** How this chat's latest order is doing. */
  status: OrderStatus | null;
  /** Only this bar shows, so it has to carry the total too. */
  shut: boolean;
  children: ReactNode;
};

/** The tiffin standing on the ticket, and where the order stands in a few words. */
export function TicketHead({ chat, status, shut, children }: Props) {
  const { title, line } = describe(chat, status, shut);
  const heading = useRef<HTMLHeadingElement>(null);
  const justPlaced = chat?.justPlaced ?? false;
  const byKeyboard = useKeyboardUser();

  // The order button is gone now. Without this, someone on a keyboard would start from the top.
  // After a click or a tap nobody needs it, and a focus box would only appear out of nowhere.
  useEffect(() => {
    if (!justPlaced || !byKeyboard.current) return;
    if (document.activeElement === document.body) heading.current?.focus();
  }, [justPlaced, byKeyboard]);

  return (
    <div className={styles.top}>
      <Tiffin
        className={styles.tiffin}
        steam={chat?.working ? "rising" : "none"}
        lifting={justPlaced}
      />
      <div className={styles.head}>
        {/* Only the title is read out by itself. The minutes change too often for that. */}
        <h2 ref={heading} tabIndex={-1} aria-live="polite">
          {title}
        </h2>
        <p>{line}</p>
      </div>
      {children}
    </div>
  );
}

function describe(
  chat: Chat | null,
  status: OrderStatus | null,
  shut: boolean,
): { title: string; line: string } {
  if (!chat) return { title: "Your ticket", line: "Nothing on it yet." };
  const { cart, preview, expired, placed, working } = chat;
  const count = cart.lines.reduce((sum, line) => sum + line.quantity, 0);
  if (count === 0 && placed) {
    if (status) return { title: STAGES[status.status], line: describeWait(status) };
    return { title: STAGES.PLACED, line: `About ${placed.order.eta_minutes} min to your door.` };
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
  if (hasMisfit(cart)) return { title: "A dish doesn’t fit", line: "Nothing is ordered yet." };
  return {
    title: expired ? "This ticket ran out of time" : "Your order so far",
    line: "Nothing is ordered yet.",
  };
}
