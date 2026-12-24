import type { OrderStatus, Status } from "./types";
import type { Words } from "./words";

export const isOver = (status: Status) => status === "DELIVERED" || status === "CANCELLED";

export function describeWait({ status, minutes_remaining }: OrderStatus, words: Words): string {
  if (status === "DELIVERED") return words.enjoy;
  if (status === "CANCELLED") return words.nothingComing;
  return minutes_remaining ? words.minutesAway(minutes_remaining) : words.almostThere;
}

export const showTime = (moment: string) =>
  new Date(moment).toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" });
