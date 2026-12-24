import { describeWait, isOver, showTime } from "@/lib/progress";
import type { OrderStatus } from "@/lib/types";
import { useWords } from "@/lib/words";
import styles from "./Progress.module.css";

/** How far an order has come, with the time of each stage. */
export function Progress({ status }: { status: OrderStatus }) {
  const over = isOver(status.status);
  const words = useWords();
  return (
    <div className={styles.progress} role="group" aria-label="Order progress">
      <ol>
        {status.timeline.map(({ status: stage, at }, index) => {
          const isNow = index === status.timeline.length - 1;
          return (
            <li
              key={stage}
              className={`${isNow ? styles.now : ""} ${stage === "CANCELLED" ? styles.cancelled : ""}`}
              aria-current={isNow ? "step" : undefined}
            >
              <span>{words.stages[stage]}</span>
              <time dateTime={at}>{showTime(at)}</time>
            </li>
          );
        })}
      </ol>
      {!over && <p>{describeWait(status, words)}</p>}
    </div>
  );
}
