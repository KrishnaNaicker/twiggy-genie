import type { Page } from "@playwright/test";

type Heard = { words: string; final?: boolean };

declare global {
  interface Window {
    /** Say something into the fake microphone. */
    hear: (heard: Heard) => void;
    failMic: (error: string) => void;
    micLanguage: string | undefined;
    /** Everything read aloud so far, and what is still to come. */
    said: { text: string; lang: string; voice: string | undefined }[];
    queue: SpeechSynthesisUtterance[];
    finishSaying: () => void;
  }
}

/** Stand in for the browser's speech engines, which need a real microphone and Google. */
export async function fakeSpeech(page: Page, { voices = ["en-US", "en-IN", "hi-IN"] } = {}) {
  await page.addInitScript((voices) => {
    let current: FakeRecognition | null = null;
    const remember = (started: FakeRecognition) => {
      current = started;
    };
    class FakeRecognition {
      lang = "";
      onresult: ((event: unknown) => void) | null = null;
      onerror: ((event: unknown) => void) | null = null;
      onend: (() => void) | null = null;
      start() {
        remember(this);
        window.micLanguage = this.lang;
      }
      stop() {
        if (current === this) current = null;
        this.onend?.();
      }
      abort() {
        this.onerror?.({ error: "aborted" });
        this.stop();
      }
    }
    window.hear = ({ words, final = false }) => {
      const heard = current;
      heard?.onresult?.({ results: [Object.assign([{ transcript: words }], { isFinal: final })] });
      if (final) heard?.stop();
    };
    window.failMic = (error) => {
      const heard = current;
      heard?.onerror?.({ error });
      heard?.stop();
    };
    Object.assign(window, { SpeechRecognition: FakeRecognition, webkitSpeechRecognition: undefined });

    window.said = [];
    window.queue = [];
    const known = voices.map((lang) => ({ lang, name: `Voice ${lang}` }));
    // A real utterance refuses a voice that isn't the browser's own.
    class FakeUtterance {
      lang = "";
      voice: { lang: string } | null = null;
      onend: (() => void) | null = null;
      onerror: (() => void) | null = null;
      constructor(readonly text: string) {}
    }
    window.finishSaying = () => {
      while (window.queue.length) window.queue.shift()!.onend?.call(null as never, null as never);
    };
    Object.assign(window, { SpeechSynthesisUtterance: FakeUtterance });
    Object.defineProperty(window, "speechSynthesis", {
      value: {
        getVoices: () => known,
        speak(utterance: FakeUtterance) {
          const { text, lang, voice } = utterance;
          if (text) window.said.push({ text, lang, voice: voice?.lang });
          window.queue.push(utterance as never);
        },
        cancel: () => {
          window.queue = [];
        },
        addEventListener() {},
        removeEventListener() {},
      },
    });
  }, voices);
}

export const hear = (page: Page, words: string, final = true) =>
  page.evaluate((heard) => window.hear(heard), { words, final });
