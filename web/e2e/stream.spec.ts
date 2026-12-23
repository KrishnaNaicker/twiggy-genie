import { expect, test } from "@playwright/test";

import { readEvents } from "../src/lib/stream";

function body(...chunks: (string | Uint8Array)[]): ReadableStream<Uint8Array> {
  const encoder = new TextEncoder();
  return new ReadableStream({
    start(controller) {
      for (const chunk of chunks) {
        controller.enqueue(typeof chunk === "string" ? encoder.encode(chunk) : chunk);
      }
      controller.close();
    },
  });
}

async function collect(stream: ReadableStream<Uint8Array>, silence?: number) {
  const events = [];
  for await (const event of readEvents(stream, silence)) events.push(event);
  return events;
}

const HELLO = 'event: text\ndata: {"text":"Under ₹300"}\n\n';
const DONE = 'event: done\ndata: {"reason":"answered"}\n\n';

test("events are read however the network cuts them up", async () => {
  const bytes = new TextEncoder().encode(HELLO + ": keep-alive\n\n" + DONE);
  const single = Array.from(bytes, (byte) => Uint8Array.of(byte));

  const expected = [
    { name: "text", data: { text: "Under ₹300" } },
    { name: "done", data: { reason: "answered" } },
  ];
  expect(await collect(body(HELLO + ": keep-alive\n\n" + DONE))).toEqual(expected);
  expect(await collect(body(...single))).toEqual(expected);
});

test("a dropped connection ends the events and loses the half-sent one", async () => {
  expect(await collect(body(HELLO, 'event: done\ndata: {"rea'))).toHaveLength(1);
});

test("a connection that breaks or goes silent ends too", async () => {
  const broken = new ReadableStream<Uint8Array>({
    start: (controller) => controller.enqueue(new TextEncoder().encode(HELLO)),
    pull: (controller) => controller.error(new Error("reset")),
  });
  expect(await collect(broken)).toHaveLength(1);

  const silent = new ReadableStream<Uint8Array>({
    start: (controller) => controller.enqueue(new TextEncoder().encode(HELLO)),
  });
  expect(await collect(silent, 50)).toHaveLength(1);
});
