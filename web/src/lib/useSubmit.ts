import { useState, type FormEvent } from "react";

import { useSlow } from "@/components/Waiting";
import { asFailure, type Failure } from "./api";

/** Send a form once at a time, and keep what went wrong. */
export function useSubmit(send: () => Promise<void>) {
  const [sending, setSending] = useState(false);
  const [failure, setFailure] = useState<Failure | null>(null);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (sending) return;
    setSending(true);
    setFailure(null);
    try {
      await send();
    } catch (error) {
      setFailure(asFailure(error));
    }
    setSending(false);
  }

  return { submit, sending, slow: useSlow(sending), failure };
}
