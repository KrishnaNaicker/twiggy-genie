"use client";

import { useRef, useState, type FormEvent } from "react";

import { useMicrophone } from "@/lib/useMicrophone";
import { useWords } from "@/lib/words";
import buttons from "./Button.module.css";
import styles from "./Write.module.css";

// The server refuses anything longer.
const LONGEST_MESSAGE = 1000;

type Props = {
  working: boolean;
  hint: string;
  /** spoken says whether any of the words came from the microphone. */
  onSend: (text: string, spoken: boolean) => void;
  onNewChat?: () => void;
  /** Genie is reading a reply out. */
  reading: boolean;
  onStopReading: () => void;
};

export function Write({ working, hint, onSend, onNewChat, reading, onStopReading }: Props) {
  const [text, setText] = useState("");
  // What was in the box before the user started to speak.
  const [typed, setTyped] = useState("");
  const words = useWords();
  // Spoken words only fill the box. The user reads them, and sends them like typed ones.
  const spoken = useRef(false);
  const mic = useMicrophone((heard) => {
    spoken.current = true;
    setText(`${typed} ${heard}`.trim().slice(0, LONGEST_MESSAGE));
  });

  function send(event: FormEvent) {
    event.preventDefault();
    if (working || !text.trim()) return;
    mic.drop();
    onSend(text.trim(), spoken.current);
    spoken.current = false;
    setText("");
  }

  function pressMic() {
    if (mic.listening) return mic.finish();
    if (working) return;
    // It would hear Genie say "Shall I place the order?".
    onStopReading();
    setTyped(text);
    mic.start();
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
          onChange={(event) => {
            // Correcting a word mustn't be undone by the next one heard.
            mic.drop();
            if (!event.target.value) spoken.current = false;
            setText(event.target.value);
          }}
          placeholder={mic.listening ? words.listening : hint}
          maxLength={LONGEST_MESSAGE}
          autoComplete="off"
          enterKeyHint="send"
        />
        {mic.available && (
          <button
            type="button"
            className={mic.listening ? styles.listening : undefined}
            aria-label={mic.listening ? words.stopListening : words.speak}
            aria-disabled={working && !mic.listening}
            onClick={pressMic}
          >
            <svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M11 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM5 11a6 6 0 0 0 12 0M11 17v2.5" />
            </svg>
          </button>
        )}
        <button type="submit" aria-label="Send" aria-disabled={working}>
          <svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M11 18V4M5 10l6-6 6 6" />
          </svg>
        </button>
      </form>
      <div className={styles.below}>
        {mic.listening ? (
          <p className={styles.note}>{words.micNote}</p>
        ) : (
          <>
            {onNewChat && (
              <button type="button" className={buttons.plain} onClick={onNewChat}>
                {words.newChat}
              </button>
            )}
            {reading && (
              <button type="button" className={buttons.plain} onClick={onStopReading}>
                {words.stopReading}
              </button>
            )}
            {mic.failed && <p className={styles.note}>{words.micFailed}</p>}
            {mic.available && !mic.failed && (
              <div className={styles.languages} role="group" aria-label={words.micLanguage}>
                <button
                  type="button"
                  aria-pressed={mic.language === "en-IN"}
                  onClick={() => mic.choose("en-IN")}
                >
                  English
                </button>
                <button
                  type="button"
                  lang="hi"
                  aria-pressed={mic.language === "hi-IN"}
                  onClick={() => mic.choose("hi-IN")}
                >
                  हिन्दी
                </button>
              </div>
            )}
          </>
        )}
      </div>
      <p className="sr" role="status">
        {mic.listening ? words.listening : mic.failed ? words.micFailed : ""}
      </p>
    </div>
  );
}
