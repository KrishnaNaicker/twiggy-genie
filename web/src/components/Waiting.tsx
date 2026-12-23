"use client";

import { useEffect, useState } from "react";

const SLOW_AFTER = 4_000;

/** Say what is loading. The server sleeps when nobody uses it, so explain a long wait. */
export function Waiting({ children }: { children: string }) {
  return (
    <p role="status">
      {useSlow(true) ? "The kitchen is waking up. This can take up to a minute." : children}
    </p>
  );
}

/** Turn true once something has been going on for a few seconds. */
export function useSlow(busy: boolean): boolean {
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    if (!busy) return;
    const timer = setTimeout(() => setSlow(true), SLOW_AFTER);
    return () => {
      clearTimeout(timer);
      setSlow(false);
    };
  }, [busy]);
  return slow;
}
