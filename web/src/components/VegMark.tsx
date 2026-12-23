import type { TicketLine } from "@/lib/types";

const MARKS = {
  veg: { label: "Veg", colour: "#1B7F3B" },
  egg: { label: "Contains egg", colour: "#8A5A00" },
  nonveg: { label: "Non-veg", colour: "#8C3B1E" },
};

/** India's food marks: a dot for veg, a triangle for non-veg. */
export function VegMark({ type }: { type: TicketLine["veg_type"] }) {
  const { label, colour } = MARKS[type];
  return (
    <svg width="17" height="17" viewBox="0 0 17 17" role="img" aria-label={label}>
      <rect x="1" y="1" width="15" height="15" fill="none" stroke={colour} strokeWidth="1.8" />
      {type === "veg" ? (
        <circle cx="8.5" cy="8.5" r="4" fill={colour} />
      ) : (
        <path d="M8.5 4.2l4.3 7.8H4.200z" fill={colour} />
      )}
    </svg>
  );
}
