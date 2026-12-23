"use client";

import { useState, type ReactNode } from "react";

import { hasMisfit, type Chat } from "@/lib/chat";
import { joinWords, limitMarks } from "@/lib/marks";
import { rupees } from "@/lib/money";
import { showTime } from "@/lib/progress";
import type {
  Cart,
  Limits,
  MentionedAllergens,
  PlacedTicket,
  Preview,
  Stamp,
  TicketLine,
} from "@/lib/types";
import type { Tracking } from "@/lib/useOrder";
import buttons from "./Button.module.css";
import styles from "./Ticket.module.css";
import { VegMark } from "./VegMark";

type Props = {
  chat: Chat;
  tracking: Tracking;
  onOrder: (confirmationId: string, ticked: string[]) => void;
  onRenew: () => void;
  onSwap: (dish: TicketLine) => void;
  /** Take a dish out. The answer is what went wrong, if anything. */
  onRemove: (dish: TicketLine) => Promise<string | null>;
};

/** The kitchen ticket. Only a preview that is still good shows stamps and an order button. */
export function Ticket({ chat, tracking, onOrder, onRenew, onSwap, onRemove }: Props) {
  const { cart, limits, preview, expired, placed, working } = chat;
  if (cart.lines.length === 0 && placed) return <Placed placed={placed} tracking={tracking} />;
  if (preview && !expired) {
    return (
      <Paper cart={cart}>
        <Sum total={preview.total} minutes={cart.eta_minutes} />
        <Checks preview={preview} landing={chat.justChecked} />
        <DeliverTo address={preview.delivery_address} />
        <OrderForm key={preview.confirmation_id} chat={chat} preview={preview} onOrder={onOrder} />
      </Paper>
    );
  }
  const last = chat.exchanges.at(-1);
  const checking = last?.steps.some(isAdding) ?? false;
  if (cart.lines.length === 0) {
    return (
      <section className={styles.ticket} aria-label="Order ticket">
        {checking ? <NextLine /> : <p>Dishes show up here as Genie adds them.</p>}
        <Marks limits={limits} />
      </section>
    );
  }
  if (hasMisfit(cart)) {
    // Checking this order could only refuse it, so offer what does help.
    return (
      <Paper
        cart={cart}
        checking={checking}
        fix={(line) => <Fix line={line} working={working} onSwap={onSwap} onRemove={onRemove} />}
      >
        <Sum total={cart.total} />
        <p className={styles.to}>You can’t order while a dish doesn’t fit your profile.</p>
      </Paper>
    );
  }
  return (
    <Paper cart={cart} checking={checking}>
      <Sum total={cart.total} />
      <Marks limits={limits} />
      <p className={styles.to}>You can order once every check has run.</p>
      {(!working || last?.byButton) && (
        <button
          type="button"
          className={`${buttons.main} ${styles.go}`}
          disabled={working}
          onClick={onRenew}
        >
          {working ? "Checking" : expired ? "Get a fresh ticket" : "Check this order"}
        </button>
      )}
    </Paper>
  );
}

type FixProps = Pick<Props, "onSwap" | "onRemove"> & { line: TicketLine; working: boolean };

/** The two ways on from a dish that no longer fits. */
function Fix({ line, working, onSwap, onRemove }: FixProps) {
  const [removing, setRemoving] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  async function remove() {
    setRemoving(true);
    setProblem(null);
    setProblem(await onRemove(line));
    setRemoving(false);
  }

  return (
    <div className={styles.fix}>
      <button type="button" disabled={working || removing} onClick={remove}>
        {removing ? "Removing" : "Remove this dish"}
      </button>
      <button type="button" disabled={working || removing} onClick={() => onSwap(line)}>
        Ask Genie to swap it
      </button>
      {problem && <p className={styles.warning}>{problem}</p>}
    </div>
  );
}

/** The ticket of an order, which stays up until the next dish is added. */
function Placed({ placed, tracking }: { placed: PlacedTicket; tracking: Tracking }) {
  const { order, ticket } = placed;
  const { status, offline, cancelling, problem, cancel } = tracking;
  const minutes = status ? status.minutes_remaining : order.eta_minutes;
  return (
    <Paper cart={ticket.cart}>
      <Sum total={order.total} minutes={minutes || null} />
      <Checks preview={ticket} ordered />
      <DeliverTo address={order.delivery_address} />
      {problem && <p className={styles.warning}>{problem}</p>}
      {status?.cancellable && (
        <>
          <button type="button" className={styles.cancel} onClick={cancel} aria-disabled={cancelling}>
            {cancelling ? "Cancelling" : "Cancel order"}
          </button>
          <p className={styles.foot}>You can cancel until the kitchen starts cooking.</p>
        </>
      )}
      {offline && <p className={styles.foot}>Live updates are paused. Trying to reconnect.</p>}
      <p className={styles.foot}>Order {order.order_id}</p>
    </Paper>
  );
}

const isAdding = (step: { tool: string; state: string }) =>
  step.tool === "add_to_cart" && step.state === "running";

type PaperProps = {
  cart: Cart;
  checking?: boolean;
  /** What to offer under a dish that doesn't fit. */
  fix?: (line: TicketLine) => ReactNode;
  children: ReactNode;
};

function Paper({ cart, checking = false, fix, children }: PaperProps) {
  return (
    <section className={styles.ticket} aria-label="Order ticket">
      <div className={styles.place}>
        <h3>{cart.restaurant_name}</h3>
        {cart.restaurant_rating !== null && <span>Rated {cart.restaurant_rating.toFixed(1)}</span>}
      </div>
      <ul>
        {cart.lines.map((line) => (
          <li key={line.dish_id} className={styles.line}>
            <VegMark type={line.veg_type} />
            <span className={styles.name}>
              {line.quantity} {line.name}
            </span>
            <span>{rupees(line.line_total)}</span>
            <small>{describeDish(line.spice_level, line.allergens)}</small>
            {!line.safe_for_you && (
              <small className={styles.warning}>{line.blocked_reasons.join(" ")}</small>
            )}
            {!line.safe_for_you && fix?.(line)}
          </li>
        ))}
      </ul>
      {checking && <NextLine />}
      {cart.delivery_problem && <p className={styles.warning}>{cart.delivery_problem}</p>}
      {children}
    </section>
  );
}

function describeDish(spice: number, allergens: string[]): string {
  const heat = spice === 0 ? "Not spicy." : `Spice ${spice} of 5.`;
  const has = allergens.map((allergen) => allergen.replace("_", " ")).join(", ");
  return has ? `${heat} Has ${has}.` : heat;
}

function NextLine() {
  return (
    <div className={`${styles.line} ${styles.next}`}>
      <span className={styles.box} aria-hidden="true" />
      <span className={styles.name}>Next dish</span>
      <span>checking</span>
    </div>
  );
}

function Sum({ total, minutes }: { total: number; minutes?: number | null }) {
  const checked = minutes !== undefined;
  return (
    <dl className={styles.sum}>
      <div>
        <dt>{checked ? "Total, no added fees" : "So far"}</dt>
        <dd>{checked ? <span className={styles.mark}>{rupees(total)}</span> : rupees(total)}</dd>
      </div>
      {checked && minutes !== null && (
        <div>
          <dt>Arrives in about</dt>
          <dd>{minutes} min</dd>
        </div>
      )}
    </dl>
  );
}

/** Limits that nothing has checked. These never look like a stamp. */
function Marks({ limits }: { limits: Limits }) {
  const marks = limitMarks(limits);
  if (marks.length === 0) return null;
  return (
    <ul className={listClass(marks.length)} aria-label="Not checked yet">
      {marks.map((mark) => (
        <li key={mark}>
          <span className={styles.unchecked}>{mark}</span>
          <small>Not checked yet</small>
        </li>
      ))}
    </ul>
  );
}

type ChecksProps = { preview: Preview; landing?: boolean; ordered?: boolean };

function Checks({ preview, landing = false, ordered = false }: ChecksProps) {
  const confirmed = preview.stamps.filter((stamp) => stamp.confirmed);
  const unsure = preview.stamps.filter((stamp) => !stamp.confirmed);
  return (
    <>
      {confirmed.length > 0 && (
        <ul
          className={`${listClass(confirmed.length)} ${landing ? styles.landing : ""}`}
          aria-label="Checked"
        >
          {confirmed.map((stamp) => (
            <li key={stamp.id}>
              <span className={styles.stamp}>{stamp.label}</span>
              <small>{stamp.detail}</small>
            </li>
          ))}
        </ul>
      )}
      {!ordered && unsure.map((stamp) => <NotConfirmed key={stamp.id} stamp={stamp} />)}
      {ordered && unsure.length > 0 && (
        <p className={styles.accepted}>
          The menu doesn’t list {joinWords(unsure.map((stamp) => stamp.id), "or")}. You chose to
          order anyway.
        </p>
      )}
      {preview.mentioned_allergens.map((dish) => (
        <Mentioned key={dish.dish_id} dish={dish} />
      ))}
    </>
  );
}

/** Three or four sit across the whole ticket. One or two, and long rows, start from the left. */
function listClass(count: number): string {
  const layout = count <= 2 ? styles.few : count <= 4 ? styles.spread : "";
  return `${styles.stamps} ${layout}`;
}

function NotConfirmed({ stamp }: { stamp: Stamp }) {
  return (
    <div className={styles.unsure}>
      <span className={styles.warn}>Not confirmed</span>
      <p>
        <b>{stamp.label}.</b> {stamp.detail}
      </p>
    </div>
  );
}

function Mentioned({ dish }: { dish: MentionedAllergens }) {
  const allergens = dish.allergens.join(" and ");
  return (
    <div className={styles.unsure}>
      <span className={styles.warn}>Has {allergens}</span>
      <p>
        <b>You mentioned {allergens}.</b> {dish.name} contains it.
      </p>
    </div>
  );
}

function DeliverTo({ address }: { address: string }) {
  return (
    <p className={styles.to}>
      Deliver to <b>{address}</b>
    </p>
  );
}

type OrderFormProps = { chat: Chat; preview: Preview; onOrder: Props["onOrder"] };

/** The tick boxes and the button. A new ticket gets a new form, so its boxes start empty. */
function OrderForm({ chat, preview, onOrder }: OrderFormProps) {
  const [ticked, setTicked] = useState<string[]>([]);
  const open = preview.needs.length - ticked.length;
  const placing = chat.working && chat.exchanges.at(-1)?.byButton;

  function tick(id: string, on: boolean) {
    setTicked(on ? [...ticked, id] : ticked.filter((other) => other !== id));
  }

  return (
    <form
      className={styles.order}
      onSubmit={(event) => {
        event.preventDefault();
        if (open === 0 && !chat.working) onOrder(preview.confirmation_id, ticked);
      }}
    >
      {preview.needs.map((need) => (
        <label key={need.id} className={styles.accept}>
          <input
            type="checkbox"
            checked={ticked.includes(need.id)}
            onChange={(event) => tick(need.id, event.target.checked)}
          />
          {need.text}
        </label>
      ))}
      <button
        type="submit"
        className={`${buttons.main} ${styles.go}`}
        disabled={open > 0 || chat.working}
        aria-describedby="ticket-foot"
      >
        {placing ? "Placing your order" : `Place order for ${rupees(preview.total)}`}
      </button>
      <p id="ticket-foot" className={styles.foot}>
        {open > 0 && `${askToTick(preview.needs.length)} `}
        {open > 0 ? "Good" : "This ticket is good"} until{" "}
        <span className={styles.time}>{showTime(preview.expires_at)}.</span>
      </p>
    </form>
  );
}

function askToTick(boxes: number): string {
  if (boxes === 1) return "Tick the box to order.";
  return boxes === 2 ? "Tick both boxes to order." : "Tick every box to order.";
}
