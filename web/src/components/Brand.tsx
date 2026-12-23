import Link from "next/link";

import styles from "./Header.module.css";

export function Brand({ href = "/" }: { href?: string }) {
  return (
    <Link href={href} className={styles.brand}>
      <svg width="28" height="35" viewBox="0 0 28 35" fill="none" stroke="currentColor" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M3 32c.8-4.500 4.800-6.500 11-6.500S24.200 27.500 25 32z" />
        <path d="M14 20.500C7 16 21 12.500 14.500 7.500 11.500 5 13 2 17 2" />
      </svg>
      Genie
    </Link>
  );
}
