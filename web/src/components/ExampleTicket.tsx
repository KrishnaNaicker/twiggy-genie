import styles from "./ExampleTicket.module.css";
import { VegMark } from "./VegMark";

const DISHES = ["1 Pav Bhaji", "1 Pani Puri"];
const STAMPS = ["Veg", "No peanuts", "Under ₹300", "30 min"];

/** A picture of what Genie makes. It says that it's an example, since nothing here was checked. */
export function ExampleTicket() {
  return (
    <figure className={styles.ticket}>
      <figcaption>Example ticket</figcaption>
      <p className={styles.place}>Chaat Corner 45</p>
      <ul>
        {DISHES.map((dish) => (
          <li key={dish} className={styles.line}>
            <VegMark type="veg" />
            <span className={styles.name}>{dish}</span>
            <span>₹136</span>
          </li>
        ))}
      </ul>
      <p className={styles.sum}>
        <span>₹272</span>
        <span>22 min</span>
      </p>
      <ul className={styles.stamps}>
        {STAMPS.map((stamp) => (
          <li key={stamp}>{stamp}</li>
        ))}
      </ul>
    </figure>
  );
}
