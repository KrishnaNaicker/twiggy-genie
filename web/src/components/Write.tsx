"use client";

import { useState, type FormEvent } from "react";

import { useWords } from "@/lib/words";
import buttons from "./Button.module.css";
import styles from "./Write.module.css";

// The server refuses anything longer.
const LONGEST_MESSAGE = 1000;

type Props = {
  working: boolean;
  hint: string;
  onSend: (text: string) => void;
  onNewChat?: () => void;
};

export function Write({ working, hint, onSend, onNewChat }: Props) {
  const [text, setText] = useState("");
  const words = useWords();

  function send(event: FormEvent) {
    event.preventDefault();
    if (working || !text.trim()) return;
    onSend(text.trim());
    setText("");
  }

  return (
    <div className={styles.write}>
      <form onSubmit={send}>
        <label className="sr" htmlFor="message">
          Message Genie
        </label>
        <input
          id="message"
          value={text}
          onChange={(event) => setText(event.target.value)}
          placeholder={hint}
          maxLength={LONGEST_MESSAGE}
          autoComplete="off"
          enterKeyHint="send"
        />
        <button type="submit" aria-label="Send" aria-disabled={working}>
          <svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M11 18V4M5 10l6-6 6 6" />
          </svg>
        </button>
      </form>
      <div className={styles.below}>
        {onNewChat && (
          <button type="button" className={buttons.plain} onClick={onNewChat}>
            {words.newChat}
          </button>
        )}
      </div>
    </div>
  );
}
