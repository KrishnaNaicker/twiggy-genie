import { ALLERGENS, CITIES, DIETS, type FoodDetails } from "@/lib/food";
import { describedBy, Field, TextField } from "./Fields";
import styles from "./Fields.module.css";

type Props = {
  details: FoodDetails;
  problems: Record<string, string>;
  onChange: (changes: Partial<FoodDetails>) => void;
  addressHint?: string;
};

/** Where to deliver and what to check every dish against. */
export function FoodFields({ details, problems, onChange, addressHint }: Props) {
  const city = { id: "city", problem: problems.city };
  // The server numbers the entries it refuses, such as allergens.2.
  const allergens = Object.keys(problems).find((name) => name.startsWith("allergens"));

  function toggle(id: string, on: boolean) {
    const rest = details.allergens.filter((allergen) => allergen !== id);
    onChange({ allergens: on ? [...rest, id] : rest });
  }

  return (
    <div className={styles.stack}>
      <fieldset className={styles.group}>
        <legend>Diet</legend>
        <div className={styles.choices}>
          {DIETS.map(({ id, label }) => (
            <label key={id}>
              <input
                type="radio"
                name="diet"
                checked={details.diet === id}
                onChange={() => onChange({ diet: id })}
              />
              {label}
            </label>
          ))}
        </div>
      </fieldset>

      <fieldset className={styles.group}>
        <legend>Allergies</legend>
        <div className={styles.choices}>
          {ALLERGENS.map(({ id, label }) => (
            <label key={id}>
              <input
                type="checkbox"
                checked={details.allergens.includes(id)}
                onChange={(event) => toggle(id, event.target.checked)}
              />
              {label}
            </label>
          ))}
        </div>
        <div className={styles.other}>
          <TextField
            id="others"
            label="Anything else"
            placeholder="sesame, kiwi"
            value={details.others}
            onChange={(event) => onChange({ others: event.target.value })}
            problem={allergens && problems[allergens]}
            hint="Menus don’t list these, so Genie will mark them “Not confirmed” and ask you first."
            autoComplete="off"
          />
        </div>
      </fieldset>

      <TextField
        id="budget"
        label="Budget for one order"
        before="₹"
        type="number"
        inputMode="numeric"
        min={1}
        max={1_000_000}
        step={1}
        required
        value={details.budget}
        onChange={(event) => onChange({ budget: event.target.value })}
        problem={problems.budget}
        hint="Genie asks again before it goes over."
      />

      <Field label="City" {...city}>
        <div className={styles.line}>
          <select
            id="city"
            required
            value={details.city}
            onChange={(event) => onChange({ city: event.target.value })}
            {...describedBy(city)}
          >
            <option value="" disabled>
              Choose a city
            </option>
            {CITIES.map((name) => (
              <option key={name}>{name}</option>
            ))}
          </select>
        </div>
      </Field>

      <TextField
        id="address"
        label="Address"
        required
        maxLength={200}
        autoComplete="street-address"
        value={details.address}
        onChange={(event) => onChange({ address: event.target.value })}
        problem={problems.address}
        hint={addressHint}
      />
    </div>
  );
}
