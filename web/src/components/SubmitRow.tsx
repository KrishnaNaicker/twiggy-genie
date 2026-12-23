import type { Failure } from "@/lib/api";
import buttons from "./Button.module.css";
import styles from "./FormPage.module.css";
import { Notice } from "./Notice";

type Props = { label: string; busyLabel: string; sending: boolean; slow: boolean; failure: Failure | null };

/** The one main button of a form, with whatever went wrong right above it. */
export function SubmitRow({ label, busyLabel, sending, slow, failure }: Props) {
  const inFields = failure !== null && Object.keys(failure.fields).length > 0;
  return (
    <div className={styles.end}>
      {failure && (
        <Notice>{inFields ? "Please check the details marked in red." : failure.message}</Notice>
      )}
      <button type="submit" className={buttons.main} aria-disabled={sending}>
        {sending ? busyLabel : failure?.unanswered ? "Try again" : label}
      </button>
      {slow && <p role="status">The kitchen is waking up. This can take up to a minute.</p>}
    </div>
  );
}
