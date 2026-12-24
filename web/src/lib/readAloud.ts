// Turns a reply into sentences for the browser's own voice.

import { plainText, readMarkdown } from "./markdown";

const HINDI = /[\u0900-\u097f]/;
const AMOUNT = /₹\s?(\d[\d,]*)(\.\d+)?/g;

/** Write amounts the way they are said, since not every voice knows the ₹ sign. */
export function sayAmounts(text: string): string {
  return text.replace(AMOUNT, (_, whole: string, part = "") => {
    const amount = whole.replaceAll(",", "") + part;
    // "₹272, about" keeps its comma.
    const comma = whole.endsWith(",") ? "," : "";
    return `${amount} ${amount === "1" ? "rupee" : "rupees"}${comma}`;
  });
}

/** Cut a reply into sentences. Chrome goes silent in the middle of a long text. */
export function toSentences(reply: string): string[] {
  return sayAmounts(plainText(readMarkdown(reply)))
    .split(/\n+|(?<=[.!?])\s+/)
    .map((sentence) => sentence.trim())
    .filter((sentence) => /[\p{L}\p{N}]/u.test(sentence));
}

/** Prefer an Indian English voice. An English one skips Hindi script, so that gets a Hindi one. */
export function pickVoice(sentence: string, voices: SpeechSynthesisVoice[]) {
  const lang = HINDI.test(sentence) ? "hi-IN" : "en-IN";
  // Android writes en_IN.
  const voice = voices.find((voice) => voice.lang.replace("_", "-") === lang);
  return { lang, voice };
}
