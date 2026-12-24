"use client";

import Link from "next/link";
import { useState } from "react";

import { asFailure, request } from "@/lib/api";
import { rupees } from "@/lib/money";
import { isOver, showTime } from "@/lib/progress";
import type { PastOrder } from "@/lib/types";
import { useLoad } from "@/lib/useLoad";
import { explainNoCancel } from "@/lib/useOrder";
import { ENGLISH } from "@/lib/words";
import buttons from "./Button.module.css";
import { FormPage } from "./FormPage";
import { Header } from "./Header";
import { Notice } from "./Notice";
import styles from "./OrdersPage.module.css";
import { Waiting } from "./Waiting";

const REFRESH_EVERY = 5_000;

const whileOnTheirWay = (orders: PastOrder[]) =>
  orders.some((order) => !isOver(order.status)) ? REFRESH_EVERY : null;

export function OrdersPage() {
  const { data: orders, failure, retry, refresh } = useLoad("/api/orders", whileOnTheirWay);
  return (
    <FormPage title="Orders" header={<Header here="orders" />}>
      <div className={styles.orders}>
        {orders ? (
          <OrderList orders={orders} onChange={refresh} />
        ) : failure ? (
          <Notice onAction={retry}>{failure.message}</Notice>
        ) : (
          <Waiting>Getting your orders</Waiting>
        )}
      </div>
    </FormPage>
  );
}

type ListProps = { orders: PastOrder[]; onChange: () => void };

function OrderList({ orders, onChange }: ListProps) {
  if (orders.length === 0) {
    return (
      <p>
        No orders yet. <Link href="/chat">Tell Genie what you’re hungry for</Link>
      </p>
    );
  }
  return (
    <ul>
      {orders.map((order) => (
        <OrderItem key={order.order_id} order={order} onChange={onChange} />
      ))}
    </ul>
  );
}

type ItemProps = { order: PastOrder; onChange: () => void };

function OrderItem({ order, onChange }: ItemProps) {
  const [cancelling, setCancelling] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const { order_id, status, minutes_remaining } = order;
  const over = isOver(status);

  async function cancel() {
    if (cancelling) return;
    setCancelling(true);
    setProblem(null);
    try {
      await request(`/api/orders/${order_id}/cancel`, { method: "POST" });
    } catch (error) {
      setProblem(explainNoCancel(asFailure(error), ENGLISH));
      setCancelling(false);
    }
    onChange();
  }

  return (
    <li className={styles.order} aria-label={`${order.restaurant_name}, ${ENGLISH.stages[status]}`}>
      <div className={styles.first}>
        <h2>{order.restaurant_name}</h2>
        <span>{rupees(order.total)}</span>
      </div>
      <p className={over ? styles.over : styles.active}>
        {ENGLISH.stages[status]}
        {!over && minutes_remaining ? `, about ${minutes_remaining} min` : ""}
      </p>
      <p>{order.lines.map((line) => `${line.quantity} ${line.name}`).join(", ")}</p>
      <p className={styles.small}>
        <time dateTime={order.placed_at}>{showDay(order.placed_at)}</time>
        <span>{order.delivery_address}</span>
        <span className={styles.id}>{order_id}</span>
      </p>
      {problem && status !== "CANCELLED" && <p className={styles.problem}>{problem}</p>}
      {order.cancellable && (
        <button type="button" className={buttons.plain} onClick={cancel} aria-disabled={cancelling}>
          {cancelling ? "Cancelling" : "Cancel order"}
        </button>
      )}
    </li>
  );
}

function showDay(moment: string): string {
  const day = new Date(moment).toLocaleDateString("en-IN", { day: "numeric", month: "short" });
  return `${day}, ${showTime(moment)}`;
}
