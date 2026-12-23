"use client";

import Link from "next/link";
import { useEffect } from "react";

import { wakeServer } from "@/lib/api";
import { useSessionState } from "@/lib/session";
import { Brand } from "./Brand";
import buttons from "./Button.module.css";
import { DemoButton } from "./DemoButton";
import { ExampleTicket } from "./ExampleTicket";
import { Split } from "./Split";
import { Tiffin } from "./Tiffin";
import styles from "./Welcome.module.css";

export function Welcome() {
  const session = useSessionState();
  useEffect(wakeServer, []);
  return (
    <Split
      leafOnPhone
      leaf={
        <div className={styles.kitchen}>
          <Tiffin steam="still" className={styles.tiffin} />
          <ExampleTicket />
        </div>
      }>
      <header className={styles.bar}>
        <Brand />
        <span>by Twiggy</span>
      </header>
      <main className={styles.words}>
        <h1>
          <span>Say what you’re hungry for.</span> Genie finds it, checks it and orders it.
        </h1>
        <p>
          Every dish is checked against your diet, allergies and budget. Nothing is ordered until
          you say so.
        </p>
        <div className={styles.start}>
          {session === "in" ? (
            <Link href="/chat" className={`${buttons.main} ${styles.link}`}>
              Go to your chat
            </Link>
          ) : (
            <>
              <DemoButton />
              <p className={styles.note}>Delhi, veg, no peanuts or sesame, ₹500. No&nbsp;sign&#8209;up.</p>
            </>
          )}
        </div>
        {session !== "in" && (
          <p className={styles.own}>
            Or use your own details: <Link href="/signup">sign up</Link> or{" "}
            <Link href="/login">log in</Link>.
          </p>
        )}
        <p className={styles.note}>This is a demo. No real food arrives, and nothing is charged.</p>
      </main>
    </Split>
  );
}
