import type { OrderStatus, Status } from "./types";

/** What each stage of an order is called, everywhere on the site. */
export const STAGES: Record<Status, string> = {
  PLACED: "Order placed",
  ACCEPTED: "The kitchen has your order",
  PREPARING: "Being cooked",
  OUT_FOR_DELIVERY: "On the way",
  DELIVERED: "Delivered",
  CANCELLED: "Cancelled",
};

export const isOver = (status: Status) => status === "DELIVERED" || status === "CANCELLED";

export function describeWait({ status, minutes_remaining }: OrderStatus): string {
  if (status === "DELIVERED") return "Enjoy your food.";
  if (status === "CANCELLED") return "Nothing is on its way.";
  return minutes_remaining ? `About ${minutes_remaining} min to your door.` : "Almost at your door.";
}

export const showTime = (moment: string) =>
  new Date(moment).toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" });
