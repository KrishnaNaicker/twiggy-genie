import type { ComponentProps, ReactNode } from "react";

import styles from "./Fields.module.css";

type FieldProps = { label: string; hint?: ReactNode; problem?: string; id: string };

/** A label, its control, and what is wrong with it. */
export function Field({ label, hint, problem, id, children }: FieldProps & { children: ReactNode }) {
  return (
    <div className={styles.field}>
      <label htmlFor={id}>{label}</label>
      {children}
      <Below id={id} hint={hint} problem={problem} />
    </div>
  );
}

function Below({ id, hint, problem }: Pick<FieldProps, "id" | "hint" | "problem">) {
  return (
    <>
      {hint && (
        <p id={`${id}-hint`} className={styles.hint}>
          {hint}
        </p>
      )}
      {problem && (
        <p id={`${id}-problem`} className={styles.problem}>
          {problem}
        </p>
      )}
    </>
  );
}

export function describedBy({ id, hint, problem }: Pick<FieldProps, "id" | "hint" | "problem">) {
  const ids = [hint && `${id}-hint`, problem && `${id}-problem`].filter(Boolean).join(" ");
  return { "aria-describedby": ids || undefined, "aria-invalid": problem ? true : undefined };
}

type TextFieldProps = FieldProps & Omit<ComponentProps<"input">, "id"> & { before?: string };

export function TextField({ label, hint, problem, id, before, ...input }: TextFieldProps) {
  return (
    <Field label={label} hint={hint} problem={problem} id={id}>
      <div className={styles.line}>
        {before && <span aria-hidden="true">{before}</span>}
        <input id={id} name={id} {...describedBy({ id, hint, problem })} {...input} />
      </div>
    </Field>
  );
}
