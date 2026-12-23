"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { asFailure, type Failure } from "@/lib/api";
import { openDemo } from "@/lib/demo";
import { Notice } from "./Notice";
import { useSlow } from "./Waiting";
import buttons from "./Button.module.css";

export function DemoButton() {
  const router = useRouter();
  const [opening, setOpening] = useState(false);
  const [failure, setFailure] = useState<Failure | null>(null);
  const slow = useSlow(opening);

  async function open() {
    if (opening) return;
    setOpening(true);
    setFailure(null);
    try {
      await openDemo();
      router.push("/chat");
    } catch (error) {
      setFailure(asFailure(error));
      setOpening(false);
    }
  }

  if (failure) return <Notice onAction={open}>{failure.message}</Notice>;
  return (
    <>
      <button type="button" className={buttons.main} onClick={open} aria-disabled={opening}>
        {opening ? "Opening the demo" : "Try a demo profile"}
      </button>
      {slow && <p role="status">The kitchen is waking up. This can take up to a minute.</p>}
    </>
  );
}
