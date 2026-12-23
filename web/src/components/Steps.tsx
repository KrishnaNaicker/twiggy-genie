"use client";

import { useState } from "react";

import type { Step } from "@/lib/chat";
import styles from "./Steps.module.css";

type Props = { steps: Step[]; working: boolean; startsOpen: boolean };

/** What Genie did in the kitchen, with the name of each tool. */
export function Steps({ steps, working, startsOpen }: Props) {
  // Follows the chat until the user opens or closes it.
  const [chosen, setChosen] = useState<boolean | null>(null);
  const open = chosen ?? startsOpen;
  const title = working ? "Working on it" : open ? countSteps(steps.length) : mostUseful(steps);

  if (steps.length === 0) return <p className={styles.steps}>Thinking</p>;
  return (
    <details className={styles.steps} open={open}>
      <summary
        onClick={(event) => {
          event.preventDefault();
          setChosen(!open);
        }}
      >
        <svg width="8" height="10" viewBox="0 0 8 10" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M2 1l4 4-4 4" />
        </svg>
        {title}
      </summary>
      <ul>
        {steps.map((step) => (
          <li key={step.id} className={styles[step.state]}>
            <span>{step.text}</span>
            <code>{step.tool}</code>
          </li>
        ))}
      </ul>
    </details>
  );
}

// What says most about a reply comes first. Reading a menu or a cart only leads up to the rest.
const TELLING = [
  "place_order",
  "cancel_order",
  "search_restaurants",
  "track_order",
  "preview_order",
  "add_to_cart",
  "update_cart_item",
];

/** Sum up a closed list in one of its own lines. */
function mostUseful(steps: Step[]): string {
  const done = steps.filter((step) => step.state === "ok");
  for (const tool of TELLING) {
    const step = done.findLast((step) => step.tool === tool);
    if (step) return step.text;
  }
  return (done.at(-1) ?? steps.at(-1))?.text ?? "";
}

const countSteps = (count: number) => (count === 1 ? "1 kitchen step" : `${count} kitchen steps`);
