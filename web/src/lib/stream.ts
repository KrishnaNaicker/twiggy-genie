import type { StreamEvent } from "./types";

// The server sends a sign of life every 15 seconds.
const LONGEST_SILENCE = 45_000;

/** Read server-sent events. It simply ends if the connection drops, so check for a last event. */
export async function* readEvents(
  body: ReadableStream<Uint8Array>,
  longestSilence = LONGEST_SILENCE,
): AsyncGenerator<StreamEvent> {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let waiting = "";
  try {
    while (true) {
      const chunk = await readWithin(reader, longestSilence);
      if (chunk === null) return;
      waiting += decoder.decode(chunk, { stream: true });
      const blocks = waiting.split("\n\n");
      waiting = blocks.pop() ?? "";
      for (const block of blocks) {
        const event = parseEvent(block);
        if (event) yield event;
      }
    }
  } finally {
    reader.cancel().catch(() => {});
  }
}

async function readWithin(
  reader: ReadableStreamDefaultReader<Uint8Array>,
  milliseconds: number,
): Promise<Uint8Array | null> {
  let timer: ReturnType<typeof setTimeout> | undefined;
  const silence = new Promise<null>((resolve) => {
    timer = setTimeout(() => resolve(null), milliseconds);
  });
  try {
    const next = reader.read().then(({ value }) => value ?? null);
    return await Promise.race([next, silence]);
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

function parseEvent(block: string): StreamEvent | null {
  let name = "";
  let data = "";
  for (const line of block.split("\n")) {
    if (line.startsWith("event: ")) name = line.slice(7);
    if (line.startsWith("data: ")) data += line.slice(6);
  }
  if (!name || !data) return null;
  return { name, data: JSON.parse(data) } as StreamEvent;
}
