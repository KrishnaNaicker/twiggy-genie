import type { ReactNode } from "react";

import { useWords } from "@/lib/words";
import styles from "./Notice.module.css";

type Props = { children: ReactNode; action?: string; onAction?: () => void };

/** Something went wrong, in plain words, with the one thing that may fix it. */
export function Notice({ children, action, onAction }: Props) {
  const words = useWords();
  return (
    <div className={styles.notice} role="alert">
      <p>{children}</p>
      {onAction && (
        <button type="button" onClick={onAction}>
          {action ?? words.tryAgain}
        </button>
      )}
    </div>
  );
}
