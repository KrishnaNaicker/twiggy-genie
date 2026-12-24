import { useCallback, useEffect, useRef, useState } from "react";

import { pickVoice, toSentences } from "./readAloud";

/** Read replies out with the browser's own voice, until they end or the user stops it. */
export function useReadAloud() {
  const [reading, setReading] = useState(false);
  // Chrome forgets sentences that nothing points to, and then never says that they ended.
  const queue = useRef<SpeechSynthesisUtterance[]>([]);

  const stop = useCallback(() => {
    queue.current = [];
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    setReading(false);
  }, []);
  useEffect(() => {
    // The first call only makes the browser load its list of voices.
    if ("speechSynthesis" in window) window.speechSynthesis.getVoices();
    return stop;
  }, [stop]);

  const read = useCallback(
    (reply: string) => {
      if (!("speechSynthesis" in window)) return;
      stop();
      const voices = window.speechSynthesis.getVoices();
      const sentences = toSentences(reply).map((sentence) => {
        const utterance = new SpeechSynthesisUtterance(sentence);
        const { lang, voice } = pickVoice(sentence, voices);
        utterance.lang = lang;
        if (voice) utterance.voice = voice;
        return utterance;
      });
      const last = sentences.at(-1);
      if (!last) return;
      const finish = () => {
        // A stopped reading may still report its end, after the next one has started.
        if (queue.current.at(-1) === last) stop();
      };
      last.onend = finish;
      last.onerror = finish;
      queue.current = sentences;
      setReading(true);
      for (const sentence of sentences) window.speechSynthesis.speak(sentence);
    },
    [stop],
  );

  /** Call this on a tap. Safari only speaks later if it also spoke during one. */
  const prepare = useCallback(() => {
    if (!("speechSynthesis" in window)) return;
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(""));
  }, []);

  return { reading, read, stop, prepare };
}
