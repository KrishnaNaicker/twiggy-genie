"use client";

import { FormPage } from "@/components/FormPage";
import styles from "@/components/FormPage.module.css";
import { Notice } from "@/components/Notice";

export default function PageError({ reset }: { reset: () => void }) {
  return (
    <FormPage title="Something went wrong">
      <div className={styles.form}>
        <Notice onAction={reset}>This page broke on our side. Your cart is safe.</Notice>
      </div>
    </FormPage>
  );
}
