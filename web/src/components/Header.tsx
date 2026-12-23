"use client";

import Link from "next/link";

import { useSessionState } from "@/lib/session";
import { Brand } from "./Brand";
import styles from "./Header.module.css";

/** The top bar for someone who is signed in. */
export function Header({ here }: { here?: "profile" | "orders" }) {
  const demo = useSessionState() === "demo";
  return (
    <header className={styles.bar}>
      <div className={styles.who}>
        <Brand href="/chat" />
        {demo && (
          <span className={styles.demo}>
            Demo<span className={styles.wide}> account</span>
          </span>
        )}
      </div>
      <nav aria-label="Account">
        <Link href="/orders" aria-current={here === "orders" ? "page" : undefined}>
          Orders
        </Link>
        <Link href="/profile" aria-current={here === "profile" ? "page" : undefined}>
          Profile
        </Link>
      </nav>
    </header>
  );
}
