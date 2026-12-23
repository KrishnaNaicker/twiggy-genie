"use client";

import { useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";

import { loginExpired, useSessionState } from "@/lib/session";
import { Waiting } from "./Waiting";
import styles from "./RequireSession.module.css";

/** Show a page only to someone who is signed in, and send anyone else to the start. */
export function RequireSession({ children }: { children: ReactNode }) {
  const router = useRouter();
  const state = useSessionState();
  useEffect(() => {
    if (state === "out") router.replace(loginExpired() ? "/login" : "/");
  }, [state, router]);

  if (state === "in" || state === "demo") return children;
  return (
    <div className={styles.waiting}>
      <Waiting>Opening Genie</Waiting>
      <noscript>Genie needs JavaScript to work. Please turn it on and reload the page.</noscript>
    </div>
  );
}
