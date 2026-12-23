import { useEffect, useState } from "react";

import { asFailure, request, stream, type Failure } from "./api";
import type { OrderStatus } from "./types";

const FIRST_WAIT = 1_000;
const LONGEST_WAIT = 15_000;

type Cancelling = { orderId: string; problem?: string };

/** Follow an order until it is delivered or cancelled, through reloads and lost connections. */
export function useOrder(orderId: string | undefined) {
  const [latest, setLatest] = useState<OrderStatus | null>(null);
  const [offline, setOffline] = useState(false);
  const [cancelled, setCancelled] = useState<Cancelling | null>(null);
  // Counting up asks the server again right away.
  const [look, setLook] = useState(0);

  useEffect(() => {
    if (!orderId) return;
    const leaving = new AbortController();
    void follow(orderId, leaving.signal, setLatest, setOffline);
    return () => leaving.abort();
  }, [orderId, look]);

  // What is known about another order says nothing about this one.
  const status = latest?.order_id === orderId ? latest : null;
  const mine = cancelled?.orderId === orderId ? cancelled : null;
  const cancelling = mine !== null && !mine.problem && status?.status !== "CANCELLED";

  async function cancel() {
    if (!orderId || cancelling) return;
    setCancelled({ orderId });
    try {
      await request(`/api/orders/${orderId}/cancel`, { method: "POST" });
    } catch (error) {
      setCancelled({ orderId, problem: explainNoCancel(asFailure(error)) });
    }
    setLook((count) => count + 1);
  }

  const problem = status?.status === "CANCELLED" ? undefined : mine?.problem;
  return { status, offline, cancelling, problem, cancel };
}

/** Word a refused cancellation. The stream shows it if the order was cancelled after all. */
export function explainNoCancel({ code, message }: Failure): string {
  const tooLate = "It’s too late to cancel. The kitchen has started cooking.";
  return code === "CANCEL_NOT_ALLOWED" ? tooLate : message;
}

export type Tracking = ReturnType<typeof useOrder>;

async function follow(
  orderId: string,
  leaving: AbortSignal,
  show: (status: OrderStatus) => void,
  setOffline: (offline: boolean) => void,
): Promise<void> {
  let pause = FIRST_WAIT;
  while (!leaving.aborted) {
    // Every try has its own, because a server that stays silent is given up on.
    const listening = new AbortController();
    const stop = () => listening.abort();
    leaving.addEventListener("abort", stop);
    try {
      for await (const event of stream(`/api/orders/${orderId}/events`, {}, listening)) {
        if (leaving.aborted) return;
        if (event.name === "order_status") {
          show(event.data);
          setOffline(false);
          pause = FIRST_WAIT;
        }
        if (event.name === "done") return;
      }
    } catch (error) {
      if (leaving.aborted) return;
      const { unanswered, status } = asFailure(error);
      // The server knows the answer and it is no, so asking again won't help.
      if (!unanswered && status < 500) return;
      setOffline(true);
    } finally {
      leaving.removeEventListener("abort", stop);
    }
    await new Promise((resolve) => setTimeout(resolve, pause));
    pause = Math.min(pause * 2, LONGEST_WAIT);
  }
}
