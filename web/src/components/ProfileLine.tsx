import Link from "next/link";

import { describeProfile } from "@/lib/marks";
import type { Profile } from "@/lib/types";
import styles from "./Talk.module.css";

/** What Genie already knows, at the start of a chat. Its place is kept while it loads. */
export function ProfileLine({ profile }: { profile: Profile | undefined }) {
  return (
    <p className={styles.profile}>
      {profile && (
        <>
          {describeProfile(profile)} <Link href="/profile">Change</Link>
        </>
      )}
    </p>
  );
}
