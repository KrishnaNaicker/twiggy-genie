import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";

import { keepMicLanguage, readMicLanguage, type MicLanguage } from "./session";

// TypeScript only knows the results. Safari and Chrome still have the old name for the rest.
type Recognition = {
  lang: string;
  interimResults: boolean;
  start(): void;
  abort(): void;
  stop(): void;
  onresult: ((event: { results: SpeechRecognitionResultList }) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
};
type Engine = new () => Recognition;

// Nothing went wrong: the user said nothing, or we stopped it ourselves.
const HARMLESS = new Set(["no-speech", "aborted"]);
// Some browsers have the engine but no service behind it, so trying again can't help.
const HOPELESS = new Set(["service-not-allowed", "network"]);

function findEngine(): Engine | undefined {
  const { SpeechRecognition, webkitSpeechRecognition } = window as unknown as Record<
    string,
    Engine | undefined
  >;
  return window.isSecureContext ? (SpeechRecognition ?? webkitSpeechRecognition) : undefined;
}

const never = () => () => {};

/** Turn speech into words with the browser's own engine. The words are only ever handed over. */
export function useMicrophone(onWords: (words: string) => void) {
  const supported = useSyncExternalStore(never, () => findEngine() !== undefined, () => false);
  const [hopeless, setHopeless] = useState(false);
  const [listening, setListening] = useState(false);
  const [failed, setFailed] = useState(false);
  const [language, setLanguage] = useState<MicLanguage>(readMicLanguage);
  const current = useRef<Recognition | null>(null);
  const hand = useRef(onWords);
  useEffect(() => {
    hand.current = onWords;
  });

  /** Stop at once. Words that come in later are not taken any more. */
  const drop = useCallback(() => {
    const recognition = current.current;
    current.current = null;
    recognition?.abort();
    setListening(false);
  }, []);
  useEffect(() => () => current.current?.abort(), []);

  function start() {
    const Engine = findEngine();
    if (!Engine || current.current) return;
    const recognition = new Engine();
    const isCurrent = () => current.current === recognition;
    recognition.lang = language;
    recognition.interimResults = true;
    recognition.onresult = ({ results }) => {
      if (!isCurrent()) return;
      const words = Array.from(results, (result) => result[0]?.transcript ?? "").join(" ");
      hand.current(words.replace(/\s+/g, " ").trim());
    };
    recognition.onerror = ({ error }) => {
      if (!isCurrent() || HARMLESS.has(error)) return;
      setFailed(true);
      if (HOPELESS.has(error)) setHopeless(true);
    };
    recognition.onend = () => {
      if (!isCurrent()) return;
      current.current = null;
      setListening(false);
    };
    current.current = recognition;
    setFailed(false);
    setListening(true);
    try {
      recognition.start();
    } catch {
      drop();
      setFailed(true);
    }
  }

  return {
    available: supported && !hopeless,
    listening,
    failed,
    language,
    choose(next: MicLanguage) {
      keepMicLanguage(next);
      setLanguage(next);
    },
    start,
    /** The user is done. The last words may still come in. */
    finish: () => current.current?.stop(),
    drop,
  };
}
