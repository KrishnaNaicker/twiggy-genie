import { useSyncExternalStore } from "react";

// The same width as in the style sheets.
const PHONE = "(max-width: 900px)";

function subscribe(listener: () => void): () => void {
  const query = window.matchMedia(PHONE);
  query.addEventListener("change", listener);
  return () => query.removeEventListener("change", listener);
}

/** Say whether the ticket is a sheet over the chat, and not beside it. */
export function useIsPhone(): boolean {
  return useSyncExternalStore(
    subscribe,
    () => window.matchMedia(PHONE).matches,
    () => false,
  );
}
