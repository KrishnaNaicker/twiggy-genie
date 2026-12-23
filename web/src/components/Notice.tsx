import type { ReactNode } from "react";

import styles from "./Notice.module.css";

type Props = { children: ReactNode; action?: string; onAction?: () => void };

/** Something went wrong, in plain words, with the one thing that may fix it. */
export function Notice({ children, action = "Try again", onAction }: Props) {
  return (
    <div className={styles.notice} role="alert">
      <p>{children}</p>
      {onAction && (
        <button type="button" onClick={onAction}>
          {action}
        </button>
      )}
    </div>
  );
}
