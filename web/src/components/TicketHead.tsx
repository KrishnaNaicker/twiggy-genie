"use client";

import { useEffect, useRef, type ReactNode } from "react";

import { hasMisfit, type Chat } from "@/lib/chat";
import { rupees } from "@/lib/money";
import { describeWait } from "@/lib/progress";
import type { OrderStatus } from "@/lib/types";
import { useKeyboardUser } from "@/lib/useKeyboardUser";
import { useWords, type Words } from "@/lib/words";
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
  const { title, line } = describe(chat, status, shut, useWords());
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
  words: Words,
): { title: string; line: string } {
  if (!chat) return { title: words.yourTicket, line: words.nothingYet };
  const { cart, preview, expired, placed, working } = chat;
  const count = cart.lines.reduce((sum, line) => sum + line.quantity, 0);
  if (count === 0 && placed) {
    if (status) {
      return { title: words.stages[status.status], line: describeWait(status, words) };
    }
    return { title: words.stages.PLACED, line: words.minutesAway(placed.order.eta_minutes) };
  }
  if (preview && !expired) {
    const total = words.totalAndTime(rupees(preview.total), cart.eta_minutes);
    return { title: words.ready, line: shut ? total : words.notOrdered };
  }
  if (working) {
    const soFar = words.soFarCount(count, rupees(cart.total));
    return { title: words.writing, line: count ? soFar : words.noDishes };
  }
  if (count === 0) return { title: words.yourTicket, line: words.nothingYet };
  if (hasMisfit(cart)) return { title: words.misfit, line: words.notOrdered };
  return {
    title: expired ? words.ranOut : words.orderSoFar,
    line: words.notOrdered,
  };
}
