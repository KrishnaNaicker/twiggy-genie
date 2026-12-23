"use client";

import Link from "next/link";

import { describeProfile } from "@/lib/marks";
import type { Profile } from "@/lib/types";
import { useLoad } from "@/lib/useLoad";
import styles from "./Talk.module.css";

/** What Genie already knows, at the start of a chat. Its place is kept while it loads. */
export function ProfileLine() {
  const { data } = useLoad<Profile>("/api/me");
  return (
    <p className={styles.profile}>
      {data && (
        <>
          {describeProfile(data)} <Link href="/profile">Change</Link>
        </>
      )}
    </p>
  );
}
