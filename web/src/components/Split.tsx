import type { ReactNode } from "react";

import styles from "./Split.module.css";

type Props = { children: ReactNode; leaf: ReactNode; leafOnPhone?: boolean };

/** Every page but the chat: words on the left, the banana leaf on the right. */
export function Split({ children, leaf, leafOnPhone = false }: Props) {
  return (
    <div className={styles.split}>
      <div className={styles.side}>{children}</div>
      <aside className={`${styles.leaf} ${leafOnPhone ? styles.stays : ""}`}>{leaf}</aside>
    </div>
  );
}
