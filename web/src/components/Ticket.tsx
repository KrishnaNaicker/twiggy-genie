"use client";

import { useState, type ReactNode } from "react";

import { BUTTON_WORDS, hasMisfit, type Chat } from "@/lib/chat";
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
import type { Failure } from "@/lib/api";
import { explainNoCancel, type Tracking } from "@/lib/useOrder";
import { useWords, type Words } from "@/lib/words";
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
  onRemove: (dish: TicketLine) => Promise<Failure | null>;
};

/** The kitchen ticket. Only a preview that is still good shows stamps and an order button. */
export function Ticket({ chat, tracking, onOrder, onRenew, onSwap, onRemove }: Props) {
  const { cart, limits, preview, expired, placed, working } = chat;
  const words = useWords();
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
        {checking ? <NextLine /> : <p>{words.empty}</p>}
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
        <p className={styles.to}>{words.cannotOrder}</p>
      </Paper>
    );
  }
  return (
    <Paper cart={cart} checking={checking}>
      <Sum total={cart.total} />
      <Marks limits={limits} />
      <p className={styles.to}>{words.afterChecks}</p>
      {(!working || last?.byButton) && (
        <button
          type="button"
          className={`${buttons.main} ${styles.go}`}
          disabled={working}
          onClick={onRenew}
        >
          {working ? words.checking : expired ? words.freshTicket : words.checkOrder}
        </button>
      )}
    </Paper>
  );
}

type FixProps = Pick<Props, "onSwap" | "onRemove"> & { line: TicketLine; working: boolean };

/** The two ways on from a dish that no longer fits. */
function Fix({ line, working, onSwap, onRemove }: FixProps) {
  const [removing, setRemoving] = useState(false);
  const [problem, setProblem] = useState<Failure | null>(null);
  const words = useWords();

  async function remove() {
    setRemoving(true);
    setProblem(null);
    setProblem(await onRemove(line));
    setRemoving(false);
  }

  return (
    <div className={styles.fix}>
      <button type="button" disabled={working || removing} onClick={remove}>
        {removing ? words.removing : words.remove}
      </button>
      <button type="button" disabled={working || removing} onClick={() => onSwap(line)}>
        {words.askToSwap}
      </button>
      {problem && (
        <p className={styles.warning}>{words.problems[problem.code] ?? problem.message}</p>
      )}
    </div>
  );
}

/** The ticket of an order, which stays up until the next dish is added. */
function Placed({ placed, tracking }: { placed: PlacedTicket; tracking: Tracking }) {
  const { order, ticket } = placed;
  const words = useWords();
  const { status, offline, cancelling, problem, cancel } = tracking;
  const minutes = status ? status.minutes_remaining : order.eta_minutes;
  return (
    <Paper cart={ticket.cart}>
      <Sum total={order.total} minutes={minutes || null} />
      <Checks preview={ticket} ordered />
      <DeliverTo address={order.delivery_address} />
      {problem && <p className={styles.warning}>{explainNoCancel(problem, words)}</p>}
      {status?.cancellable && (
        <>
          <button type="button" className={styles.cancel} onClick={cancel} aria-disabled={cancelling}>
            {cancelling ? words.cancelling : words.cancelOrder}
          </button>
          <p className={styles.foot}>{words.canCancel}</p>
        </>
      )}
      {offline && <p className={styles.foot}>{words.offline}</p>}
      <p className={styles.foot}>{words.orderId(order.order_id)}</p>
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
  const words = useWords();
  return (
    <section className={styles.ticket} aria-label="Order ticket">
      <div className={styles.place}>
        <h3>{cart.restaurant_name}</h3>
        {cart.restaurant_rating !== null && (
          <span>{words.rated(cart.restaurant_rating.toFixed(1))}</span>
        )}
      </div>
      <ul>
        {cart.lines.map((line) => (
          <li key={line.dish_id} className={styles.line}>
            <VegMark type={line.veg_type} />
            <span className={styles.name}>
              {line.quantity} {line.name}
            </span>
            <span>{rupees(line.line_total)}</span>
            <small>{describeDish(line.spice_level, line.allergens, words)}</small>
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

function describeDish(spice: number, allergens: string[], words: Words): string {
  const heat = words.spice(spice);
  const has = allergens.map((allergen) => allergen.replace("_", " ")).join(", ");
  return has ? `${heat} ${words.has(has)}` : heat;
}

function NextLine() {
  const words = useWords();
  return (
    <div className={`${styles.line} ${styles.next}`}>
      <span className={styles.box} aria-hidden="true" />
      <span className={styles.name}>{words.nextDish}</span>
      <span>{words.checkingDish}</span>
    </div>
  );
}

function Sum({ total, minutes }: { total: number; minutes?: number | null }) {
  const checked = minutes !== undefined;
  const words = useWords();
  return (
    <dl className={styles.sum}>
      <div>
        <dt>{checked ? words.total : words.soFar}</dt>
        <dd>{checked ? <span className={styles.mark}>{rupees(total)}</span> : rupees(total)}</dd>
      </div>
      {checked && minutes !== null && (
        <div>
          <dt>{words.arrives}</dt>
          <dd>{words.minutes(minutes)}</dd>
        </div>
      )}
    </dl>
  );
}

/** Limits that nothing has checked. These never look like a stamp. */
function Marks({ limits }: { limits: Limits }) {
  const words = useWords();
  const marks = limitMarks(limits, words);
  if (marks.length === 0) return null;
  return (
    <ul className={listClass(marks.length)} aria-label={words.notChecked}>
      {marks.map((mark) => (
        <li key={mark}>
          <span className={styles.unchecked}>{mark}</span>
          <small>{words.notChecked}</small>
        </li>
      ))}
    </ul>
  );
}

type ChecksProps = { preview: Preview; landing?: boolean; ordered?: boolean };

function Checks({ preview, landing = false, ordered = false }: ChecksProps) {
  const words = useWords();
  const confirmed = preview.stamps.filter((stamp) => stamp.confirmed);
  const unsure = preview.stamps.filter((stamp) => !stamp.confirmed);
  return (
    <>
      {confirmed.length > 0 && (
        <ul
          className={`${listClass(confirmed.length)} ${landing ? styles.landing : ""}`}
          aria-label={words.checked}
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
          {words.orderedAnyway(joinWords(unsure.map((stamp) => stamp.id), words.or))}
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
  const words = useWords();
  return (
    <div className={styles.unsure}>
      <span className={styles.warn}>{words.notConfirmed}</span>
      <p>
        <b>{stamp.label}.</b> {stamp.detail}
      </p>
    </div>
  );
}

function Mentioned({ dish }: { dish: MentionedAllergens }) {
  const words = useWords();
  const allergens = dish.allergens.join(` ${words.and} `);
  return (
    <div className={styles.unsure}>
      <span className={styles.warn}>{words.hasAllergen(allergens)}</span>
      <p>
        <b>{words.youMentioned(allergens)}</b> {words.containsIt(dish.name)}
      </p>
    </div>
  );
}

function DeliverTo({ address }: { address: string }) {
  const words = useWords();
  return (
    <p className={styles.to}>
      {words.deliverTo} <b>{address}</b>
    </p>
  );
}

type OrderFormProps = { chat: Chat; preview: Preview; onOrder: Props["onOrder"] };

/** The tick boxes and the button. A new ticket gets a new form, so its boxes start empty. */
function OrderForm({ chat, preview, onOrder }: OrderFormProps) {
  const [ticked, setTicked] = useState<string[]>([]);
  const open = preview.needs.length - ticked.length;
  const words = useWords();
  const [before, after] = words.goodUntil(open > 0);
  const placing = chat.working && chat.exchanges.at(-1)?.asked === BUTTON_WORDS.order;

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
        {placing ? words.placing : words.placeOrder(rupees(preview.total))}
      </button>
      <p id="ticket-foot" className={styles.foot}>
        {open > 0 && `${words.tickToOrder(preview.needs.length)} `}
        {before} <span className={styles.time}>{showTime(preview.expires_at)}</span>
        {after}
      </p>
    </form>
  );
}
