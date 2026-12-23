import type { ReactNode } from "react";

import { Brand } from "./Brand";
import styles from "./FormPage.module.css";
import { Split } from "./Split";
import { Tiffin } from "./Tiffin";

type Props = {
  title: string;
  intro?: ReactNode;
  header?: ReactNode;
  /** Words under the tiffin, for the pages that ask about food. */
  beside?: string;
  children: ReactNode;
};

export const CHECKED_AGAINST =
  "Genie checks every dish against these details before it reaches your cart.";

export function FormPage({ title, intro, header, beside, children }: Props) {
  return (
    <Split
      leaf={
        <div className={styles.beside}>
          <Tiffin />
          {beside && <p>{beside}</p>}
        </div>
      }
    >
      {header ?? (
        <header className={styles.bar}>
          <Brand />
        </header>
      )}
      <main className={styles.page}>
        <h1>{title}</h1>
        {intro && <div className={styles.intro}>{intro}</div>}
        {children}
      </main>
    </Split>
  );
}
