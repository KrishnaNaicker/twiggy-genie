// The shapes the API sends. docs/GENIE_API.md explains each one.

export type Language = "en" | "hinglish";

export type Diet = "veg" | "jain" | "eggetarian" | "nonveg";

export type Profile = {
  name: string;
  email: string | null;
  diet: Diet;
  allergens: string[];
  budget: number;
  city: string;
  address: string;
};

export type Limits = {
  diet: Diet | null;
  avoid: string[];
  max_total: number | null;
  max_dish_price: number | null;
  max_eta_minutes: number | null;
};

export type TicketLine = {
  dish_id: string;
  name: string;
  quantity: number;
  unit_price: number;
  line_total: number;
  safe_for_you: boolean;
  blocked_reasons: string[];
  veg_type: "veg" | "egg" | "nonveg";
  spice_level: number;
  allergens: string[];
};

export type Cart = {
  restaurant_id: string | null;
  restaurant_name: string | null;
  restaurant_rating: number | null;
  lines: TicketLine[];
  total: number;
  eta_minutes: number | null;
  deliverable: boolean;
  delivery_problem: string | null;
};

export type Stamp = { id: string; label: string; confirmed: boolean; detail: string };
export type Need = { id: string; text: string };
export type MentionedAllergens = { dish_id: string; name: string; allergens: string[] };

export type Preview = {
  confirmation_id: string;
  expires_at: string;
  cart: Cart;
  delivery_address: string;
  total: number;
  stamps: Stamp[];
  needs: Need[];
  mentioned_allergens: MentionedAllergens[];
};

export type Order = {
  order_id: string;
  status: string;
  total: number;
  eta_minutes: number;
  delivery_address: string;
  placed_at: string;
};

export type Status =
  | "PLACED"
  | "ACCEPTED"
  | "PREPARING"
  | "OUT_FOR_DELIVERY"
  | "DELIVERED"
  | "CANCELLED";

export type OrderStatus = {
  order_id: string;
  status: Status;
  timeline: { status: Status; at: string }[];
  eta_minutes: number;
  minutes_remaining: number | null;
  cancellable: boolean;
};

export type PastOrder = {
  order_id: string;
  restaurant_name: string;
  lines: { name: string; quantity: number; line_total: number }[];
  total: number;
  delivery_address: string;
  placed_at: string;
  status: Status;
  minutes_remaining: number | null;
  cancellable: boolean;
};

export type PlacedTicket = { order: Order; ticket: Preview };

export type SavedStep = {
  id: string;
  tool: string;
  label: string;
  ok: boolean;
  summary: string;
};

export type SavedMessage = {
  role: "user" | "assistant";
  text: string;
  by_button: boolean;
  steps: SavedStep[];
};

/** What the user ordered most from one place, at today's prices. */
export type Usual = {
  restaurant_name: string;
  lines: { dish_id: string; name: string; quantity: number }[];
  total: number;
};

export type SavedChat = {
  id: string;
  messages: SavedMessage[];
  limits: Limits;
  cart: Cart;
  preview: Preview | null;
  placed: PlacedTicket | null;
  busy: boolean;
  language: Language;
  usual: Usual | null;
};

export type DoneReason = "answered" | "question" | "awaiting_yes" | "ordered" | "delivery_finished";

export type StreamEvent =
  | { name: "language"; data: { language: Language } }
  | { name: "text"; data: { text: string } }
  | { name: "tool_call"; data: { id: string; tool: string; label: string } }
  | { name: "tool_result"; data: { id: string; ok: boolean; summary: string } }
  | { name: "cart"; data: { cart: Cart; limits: Limits } }
  | { name: "preview"; data: Preview }
  | { name: "order"; data: Order }
  | { name: "order_status"; data: OrderStatus }
  | { name: "done"; data: { reason: DoneReason } }
  | { name: "error"; data: { code: string; message: string; retryable: boolean } };
